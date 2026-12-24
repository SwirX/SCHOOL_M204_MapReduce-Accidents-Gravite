#!/usr/bin/env bash
set -euo pipefail

C="$(cd "$(dirname "$0")" && pwd)"
D="${1:-$C/../data/echantillon}"
S="${2:-$C/../resultats}"
mkdir -p "$S"
cat "$D"/*.csv | python3 "$C/mapper_jointure.py" 2>/dev/null | LC_ALL=C sort \
  | python3 "$C/reducer_jointure.py" > "$S/job1.tsv"

for COL in lum atm; do
python3 "$C/mapper_taux.py" $COL < "$S/job1.tsv" 2>/dev/null | LC_ALL=C sort \
  | python3 "$C/combiner_taux.py" | LC_ALL=C sort | python3 "$C/reducer_taux.py" > "$S/$COL.tsv"
python3 "$C/sequentiel.py" "$D" $COL > "$S/${COL}_sequentiel.tsv"
if diff "$S/$COL.tsv" "$S/${COL}_sequentiel.tsv"; then
  echo "$COL : identique au programme séquentiel ($(wc -l < "$S/$COL.tsv") clés)"
fi
done
