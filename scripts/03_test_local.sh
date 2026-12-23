#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p results/local

cat data/echantillon/*.csv \
  | python3 projets/accidents/job1_jointure/mapper.py \
  | LC_ALL=C sort \
  | python3 projets/accidents/job1_jointure/reducer.py \
  > results/local/job1_jointure.csv

lignes_jointes=$(wc -l < results/local/job1_jointure.csv)
usagers_attendus=$(tail -q -n +2 data/echantillon/usagers-*.csv | wc -l)

echo "job1: $lignes_jointes lignes jointes, $usagers_attendus usagers dans l'echantillon"

if [ "$lignes_jointes" -ne "$usagers_attendus" ]; then
  echo "ECHEC: chaque usager doit apparaitre exactement une fois" >&2
  exit 1
fi
echo "OK"
