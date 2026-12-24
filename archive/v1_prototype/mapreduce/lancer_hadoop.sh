#!/usr/bin/env bash
set -euo pipefail

C="$(cd "$(dirname "$0")" && pwd)"
CSV="${1:-$C/../data/brut}"
BASE="${2:-/user/${USER:-hadoop}/accidents}"
COMBINER="${COMBINER:-sans}"

lancer() {
  hadoop jar "$HADOOP_STREAMING_JAR" "$@"
}

if ! hadoop fs -test -d "$BASE/entree"; then
  hadoop fs -mkdir -p "$BASE/entree"
  hadoop fs -put "$CSV"/*.csv "$BASE/entree/"
fi
hadoop fs -rm -r -f "$BASE/job1" "$BASE/job2_lum" "$BASE/job3_atm"

if [ -z "${HADOOP_STREAMING_JAR:-}" ]; then
  HADOOP_STREAMING_JAR="$(ls /usr/local/hadoop/share/hadoop/tools/lib/hadoop-streaming-*.jar | head -n 1)"
  export HADOOP_STREAMING_JAR
fi

lancer job1 -D mapreduce.job.name="Job1 jointure" -D mapreduce.job.reduces=2 \
  -files "$C/mapper_jointure.py,$C/reducer_jointure.py" \
  -input "$BASE/entree" -output "$BASE/job1" \
  -mapper "python3 mapper_jointure.py" -reducer "python3 reducer_jointure.py"

lancer_taux() {
  local nom="$1" col="$2" sortie="$3"
  local opt=()
  if [ "$COMBINER" = avec ]; then
    opt=(-combiner "python3 combiner_taux.py")
  fi
  lancer "$nom" -D mapreduce.job.name="$nom $col" -D mapreduce.job.reduces=1 \
    -files "$C/mapper_taux.py,$C/combiner_taux.py,$C/reducer_taux.py" \
    -input "$BASE/job1" -output "$BASE/$sortie" \
    -mapper "python3 mapper_taux.py $col" "${opt[@]}" -reducer "python3 reducer_taux.py"
}

lancer_taux job2 lum job2_lum
lancer_taux job3 atm job3_atm
