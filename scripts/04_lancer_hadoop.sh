#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

TAILLE="${1:-10pct}"
MODE="${2:-tous}"

case "$TAILLE" in
  plein | 50pct | 10pct) ;;
  *)
    echo "taille inconnue: $TAILLE (attendu: plein, 50pct, 10pct)" >&2
    exit 1
    ;;
esac

ID_RUN="$(date +%y%m%d-%H%M%S)"
DOSSIER_SORTIE="results/hadoop/$TAILLE"
mkdir -p "$DOSSIER_SORTIE"

docker compose exec -T \
  -e TAILLE="$TAILLE" \
  -e ID_RUN="$ID_RUN" \
  -e MODE="$MODE" \
  namenode bash -s <<'CONTENEUR' | tee "$DOSSIER_SORTIE/journal_$ID_RUN.txt"
set -euo pipefail

ENTREE="/accidents/$TAILLE/entree"
JOB1="/accidents/$TAILLE/job1"
JOB2="/accidents/$TAILLE/job2"
JOB3="/accidents/$TAILLE/job3"
JOB2_SANS="/accidents/$TAILLE/job2_sans_combiner"

hdfs dfs -mkdir -p "$ENTREE"
hdfs dfs -put -f "/donnees/propres/$TAILLE/"*.csv "$ENTREE/"

lancer_job() {
  local nom="$1" dossier="$2" entree="$3" sortie="$4" combiner="$5"
  local fichiers="/projets/accidents/$dossier/mapper.py,/projets/accidents/$dossier/reducer.py"
  local options_combiner=()
  if [ "$combiner" = "avec" ]; then
    fichiers="$fichiers,/projets/accidents/$dossier/combiner.py"
    options_combiner=(-combiner "python3 combiner.py")
  fi
  local debut fin
  debut=$(date +%s%3N)
  mapred streaming \
    -D "mapreduce.job.name=$nom" \
    -D mapreduce.job.reduces=2 \
    -files "$fichiers" \
    -input "$entree" \
    -output "$sortie" \
    -mapper "python3 mapper.py" \
    "${options_combiner[@]}" \
    -reducer "python3 reducer.py"
  fin=$(date +%s%3N)
  echo "TEMPS $nom $((fin - debut))"
}

if [ "$MODE" = "job1-map-side" ]; then
  ENTREE_USAGERS="/accidents/$TAILLE/entree_usagers"
  JOB1BIS="/accidents/$TAILLE/job1bis"
  hdfs dfs -mkdir -p "$ENTREE_USAGERS"
  hdfs dfs -put -f "/donnees/propres/$TAILLE/"usagers-*.csv "$ENTREE_USAGERS/"
  hdfs dfs -rm -r -f "$JOB1BIS"
  CACHE="/projets/accidents/job1bis_map_side/mapper.py"
  for fichier in /donnees/propres/$TAILLE/caract-*.csv; do
    CACHE="$CACHE,$fichier"
  done
  debut=$(date +%s%3N)
  mapred streaming \
    -D "mapreduce.job.name=job1bis_map_side_${TAILLE}_${ID_RUN}" \
    -D mapreduce.job.reduces=0 \
    -files "$CACHE" \
    -input "$ENTREE_USAGERS" \
    -output "$JOB1BIS" \
    -mapper "python3 mapper.py" \
    -reducer "cat"
  fin=$(date +%s%3N)
  echo "TEMPS job1bis_map_side_${TAILLE}_${ID_RUN} $((fin - debut))"
  exit 0
fi

if [ "$MODE" = "job2-sans-combiner" ]; then
  hdfs dfs -rm -r -f "$JOB2_SANS"
  lancer_job "job2_lum_agg_${TAILLE}_sanscombiner_${ID_RUN}" job2_lum_agg "$JOB1" "$JOB2_SANS" sans
  exit 0
fi

hdfs dfs -rm -r -f "$JOB1" "$JOB2" "$JOB3"

lancer_job "job1_jointure_${TAILLE}_${ID_RUN}" job1_jointure "$ENTREE" "$JOB1" sans
lancer_job "job2_lum_agg_${TAILLE}_${ID_RUN}" job2_lum_agg "$JOB1" "$JOB2" avec
lancer_job "job3_atm_${TAILLE}_${ID_RUN}" job3_atm "$JOB1" "$JOB3" avec
CONTENEUR

if [ "$MODE" = "job1-map-side" ]; then
  docker compose exec -T namenode hdfs dfs -cat "/accidents/$TAILLE/job1bis/part-*" \
    > "$DOSSIER_SORTIE/job1bis_map_side.csv"
  echo "SORTIES $TAILLE: $(wc -l < "$DOSSIER_SORTIE/job1bis_map_side.csv") lignes jointes (jointure cote map)"
fi

if [ "$MODE" = "tous" ]; then
  copier_sortie() {
    docker compose exec -T namenode hdfs dfs -cat "$1/part-*"
  }
  copier_sortie "/accidents/$TAILLE/job1" > "$DOSSIER_SORTIE/job1_jointure.csv"
  copier_sortie "/accidents/$TAILLE/job2" > "$DOSSIER_SORTIE/job2_lum_agg.csv"
  copier_sortie "/accidents/$TAILLE/job3" > "$DOSSIER_SORTIE/job3_atm.csv"
  echo "SORTIES $TAILLE: $(wc -l < "$DOSSIER_SORTIE/job1_jointure.csv") lignes jointes, $(wc -l < "$DOSSIER_SORTIE/job2_lum_agg.csv") couples lum-agg, $(wc -l < "$DOSSIER_SORTIE/job3_atm.csv") situations de meteo"
fi

echo "RUN $ID_RUN taille=$TAILLE mode=$MODE"
