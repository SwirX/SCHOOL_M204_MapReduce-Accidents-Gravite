#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

TAILLE="${1:-plein}"
DOSSIER="data/propres/$TAILLE"
BASE="/tmp/opencode/comparaison_$TAILLE.db"
CSV="results/comparaison_sql_$TAILLE.csv"
SORTIE_SQL="/tmp/opencode/jointure_sqlite_$TAILLE.tsv"

rm -f "$BASE"

echo "étape,secondes" > "$CSV"

mesurer() {
  local libelle="$1"
  shift
  local debut fin secondes
  debut=$(date +%s%3N)
  "$@"
  fin=$(date +%s%3N)
  secondes=$(awk -v ms="$((fin - debut))" 'BEGIN { printf "%.2f", ms / 1000 }')
  echo "$libelle,$secondes" >> "$CSV"
  echo "$libelle: ${secondes}s"
}

charger() {
  sqlite3 "$BASE" <<SQL
CREATE TABLE caracteristiques (Num_Acc TEXT, lum TEXT, atm TEXT, agg TEXT);
CREATE TABLE usagers (Num_Acc TEXT, grav TEXT);
.mode csv
.separator ";"
.import --skip 1 $DOSSIER/caract-2019.csv caracteristiques
.import --skip 1 $DOSSIER/caract-2020.csv caracteristiques
.import --skip 1 $DOSSIER/caract-2021.csv caracteristiques
.import --skip 1 $DOSSIER/usagers-2019.csv usagers
.import --skip 1 $DOSSIER/usagers-2020.csv usagers
.import --skip 1 $DOSSIER/usagers-2021.csv usagers
SQL
}

requetee() {
  sqlite3 -separator $'\t' "$BASE" \
    "SELECT c.Num_Acc, c.lum, c.agg, c.atm, u.grav FROM caracteristiques c JOIN usagers u ON c.Num_Acc = u.Num_Acc;" \
    > "$SORTIE_SQL"
}

mesurer "creation_base_sqlite" charger

lignes_caract=$(sqlite3 "$BASE" "SELECT COUNT(*) FROM caracteristiques;")
lignes_usagers=$(sqlite3 "$BASE" "SELECT COUNT(*) FROM usagers;")
echo "accidents_sqlite,$lignes_caract" >> "$CSV"
echo "usagers_sqlite,$lignes_usagers" >> "$CSV"
echo "base: $lignes_caract accidents, $lignes_usagers usagers"

mesurer "index_sqlite" sqlite3 "$BASE" "CREATE INDEX idx_usagers_num ON usagers(Num_Acc);"
mesurer "jointure_sqlite_indexee" requetee

lignes_sql=$(wc -l < "$SORTIE_SQL")
echo "lignes_sqlite,$lignes_sql" >> "$CSV"
echo "jointure SQLite: $lignes_sql lignes"

echo "--- MapReduce (même taille, depuis results/mesures.csv) ---"
if [ -f results/mesures.csv ]; then
  awk -F, -v t="$TAILLE" '$1=="job1_jointure" && $2==t {print "job1_mapreduce," $4}' results/mesures.csv
  awk -F, -v t="$TAILLE" '$1=="job1_jointure" && $2==t {print "job1_mapreduce," $4}' results/mesures.csv >> "$CSV"
fi

column -s, -t "$CSV"
