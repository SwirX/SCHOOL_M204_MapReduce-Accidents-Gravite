#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p results/local

filtrer_compteurs() { grep -v '^reporter:' || true; }

cat data/echantillon/*.csv \
  | python3 projets/accidents/job1_jointure/mapper.py 2> >(filtrer_compteurs >&2) \
  | LC_ALL=C sort \
  | python3 projets/accidents/job1_jointure/reducer.py \
  > results/local/job1_jointure.csv

lignes_jointes=$(wc -l < results/local/job1_jointure.csv)
usagers_attendus=$(tail -q -n +2 data/echantillon/usagers-*.csv | wc -l)

echo "job1: $lignes_jointes lignes jointes / $usagers_attendus usagers dans l'echantillon"

if [ "$lignes_jointes" -ne "$usagers_attendus" ]; then
  echo "ECHEC: chaque usager doit apparaitre exactement une fois" >&2
  exit 1
fi

cat results/local/job1_jointure.csv \
  | python3 projets/accidents/job2_lum_agg/mapper.py 2> >(filtrer_compteurs >&2) \
  | LC_ALL=C sort \
  | python3 projets/accidents/job2_lum_agg/reducer.py \
  > results/local/job2_lum_agg.csv

cat results/local/job1_jointure.csv \
  | python3 projets/accidents/job3_atm/mapper.py 2> >(filtrer_compteurs >&2) \
  | LC_ALL=C sort \
  | python3 projets/accidents/job3_atm/reducer.py \
  > results/local/job3_atm.csv

usagers_gravite_connue=$(tail -q -n +2 data/echantillon/usagers-*.csv \
  | awk -F';' '$2 != "-1"' | wc -l)
connus_job2=$(awk -F'\t' '{somme += $2} END {print somme}' results/local/job2_lum_agg.csv)
connus_job3=$(awk -F'\t' '{somme += $2} END {print somme}' results/local/job3_atm.csv)
graves_job2=$(awk -F'\t' '{somme += $3} END {print somme}' results/local/job2_lum_agg.csv)
graves_job3=$(awk -F'\t' '{somme += $3} END {print somme}' results/local/job3_atm.csv)

echo "job2: $(wc -l < results/local/job2_lum_agg.csv) couples lum-agg, $connus_job2 usagers, $graves_job2 graves"
echo "job3: $(wc -l < results/local/job3_atm.csv) situations de meteo, $connus_job3 usagers, $graves_job3 graves"

if [ "$connus_job2" -ne "$usagers_gravite_connue" ] || [ "$connus_job3" -ne "$usagers_gravite_connue" ]; then
  echo "ECHEC: les deux jobs doivent couvrir exactement les usagers de gravite connue" >&2
  exit 1
fi

if [ "$graves_job2" -ne "$graves_job3" ] || [ "$graves_job2" -eq 0 ]; then
  echo "ECHEC: le meme nombre d'usagers graves doit sortir des deux jobs" >&2
  exit 1
fi

echo "OK"
