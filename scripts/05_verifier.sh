#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

TAILLE="${1:-10pct}"
DOSSIER_PROPRES="data/propres/$TAILLE"
DOSSIER_HADOOP="results/hadoop/$TAILLE"
DOSSIER_SEQUENTIEL="results/sequentiel/$TAILLE"

mkdir -p "$DOSSIER_SEQUENTIEL"

python3 projets/accidents/sequentiel.py jointure "$DOSSIER_PROPRES" \
  > "$DOSSIER_SEQUENTIEL/job1_jointure.csv"
python3 projets/accidents/sequentiel.py lum_agg "$DOSSIER_SEQUENTIEL/job1_jointure.csv" \
  > "$DOSSIER_SEQUENTIEL/job2_lum_agg.csv"
python3 projets/accidents/sequentiel.py atm "$DOSSIER_SEQUENTIEL/job1_jointure.csv" \
  > "$DOSSIER_SEQUENTIEL/job3_atm.csv"

TRIAGE=$(mktemp -d)
trap 'rm -rf "$TRIAGE"' EXIT

ecarts=0
for nom in job1_jointure job2_lum_agg job3_atm; do
  if [ ! -f "$DOSSIER_HADOOP/$nom.csv" ]; then
    echo "$nom: ABSENT de $DOSSIER_HADOOP - lancez d'abord 04_lancer_hadoop.sh $TAILLE" >&2
    exit 1
  fi
  LC_ALL=C sort "$DOSSIER_HADOOP/$nom.csv" > "$TRIAGE/hadoop"
  LC_ALL=C sort "$DOSSIER_SEQUENTIEL/$nom.csv" > "$TRIAGE/sequentiel"
  if diff -q "$TRIAGE/hadoop" "$TRIAGE/sequentiel" > /dev/null; then
    echo "$nom: identique au programme sequentiel ($(wc -l < "$TRIAGE/hadoop") lignes)"
  else
    echo "$nom: ECARTS avec le programme sequentiel"
    diff "$TRIAGE/hadoop" "$TRIAGE/sequentiel" | head -10
    ecarts=1
  fi
done

exit $ecarts
