#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

CSV="results/mesures.csv"
HISTORIQUE="http://localhost:19888/ws/v1/history/mapreduce/jobs"

echo "job,taille,combiner,secondes,map_input_records,map_output_records,combine_input_records,reduce_input_records,reduce_shuffle_bytes" > "$CSV"

lire_compteurs() {
  local nom="$1" id=""
  for _ in $(seq 1 30); do
    id=$(curl -s "$HISTORIQUE" | python3 -c "
import json, sys
jobs = json.load(sys.stdin)['jobs']['job']
print(next((job['id'] for job in jobs if job['name'] == sys.argv[1]), ''))" "$nom")
    if [ -n "$id" ]; then
      break
    fi
    sleep 2
  done
  if [ -z "$id" ]; then
    echo "0,0,0,0,0"
    return 0
  fi
  curl -s "$HISTORIQUE/$id/counters" | python3 -c "
import json, sys

groupes = json.load(sys.stdin)['jobCounters']['counterGroup']
valeurs = {}
for groupe in groupes:
    compteurs = groupe['counter']
    if isinstance(compteurs, list):
        valeurs.update({compteur['name']: compteur['totalCounterValue'] for compteur in compteurs})
    else:
        valeurs[compteurs['name']] = compteurs['totalCounterValue']
print(','.join(str(valeurs.get(nom, 0)) for nom in (
    'MAP_INPUT_RECORDS',
    'MAP_OUTPUT_RECORDS',
    'COMBINE_INPUT_RECORDS',
    'REDUCE_INPUT_RECORDS',
    'REDUCE_SHUFFLE_BYTES',
)))"
}

enregistrer() {
  local journal="$1" taille="$2" avec_combiner="$3"
  while read -r _ nom millisecondes; do
    type_job=$(echo "$nom" | sed -E 's/_(10pct|50pct|plein).*//')
    compteurs=$(lire_compteurs "$nom")
    secondes=$(awk -v ms="$millisecondes" 'BEGIN { printf "%.1f", ms / 1000 }')
    echo "$type_job,$taille,$avec_combiner,$secondes,$compteurs" >> "$CSV"
  done < <(grep '^TEMPS ' "$journal")
}

for taille in 10pct 50pct plein; do
  echo "== Mesures $taille"
  ./scripts/04_lancer_hadoop.sh "$taille" > /dev/null
  journal=$(ls -t "results/hadoop/$taille"/journal_*.txt | head -1)
  enregistrer "$journal" "$taille" oui
done

echo "== Mesures job2 sans combiner (10pct)"
./scripts/04_lancer_hadoop.sh 10pct job2-sans-combiner > /dev/null
journal=$(ls -t results/hadoop/10pct/journal_*.txt | head -1)
enregistrer "$journal" 10pct non

column -s, -t "$CSV"
