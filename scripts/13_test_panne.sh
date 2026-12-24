#!/usr/bin/env bash
set -uo pipefail

cd "$(dirname "$0")/.."

RAPPORT="results/panne.txt"
FICHIER="/accidents/plein/entree/usagers-2019.csv"
ENTREE="/accidents/plein/entree"
JOB="/accidents/plein/job1"
REFERENCE="data/propres/plein/usagers-2019.csv"
ATTENTE_MAX=1200

live_datanodes() {
  docker compose exec -T namenode hdfs dfsadmin -report 2>/dev/null \
    | sed -n 's/^Live datanodes (\([0-9]*\)):/\1/p' | head -1
}

attendre() {
  local voulu="$1" depart actuel
  depart=$(date +%s)
  while true; do
    actuel=$(live_datanodes)
    if [ "$actuel" = "$voulu" ]; then
      echo "$(( $(date +%s) - depart ))"
      return 0
    fi
    if [ $(( $(date +%s) - depart )) -gt "$ATTENTE_MAX" ]; then
      echo "timeout (toujours $actuel)"
      return 1
    fi
    sleep 15
  done
}

lire_cinq_fois() {
  local i
  for i in 1 2 3 4 5; do
    docker compose exec -T namenode bash -c "
      hdfs dfs -cat $FICHIER > /tmp/copie.csv 2>/dev/null
      echo \"  lecture $i : \$(wc -l < /tmp/copie.csv) lignes, md5=\$(md5sum /tmp/copie.csv | cut -c1-32)\"
    " 2>/dev/null
  done
  echo "  reference : $(wc -l < "$REFERENCE") lignes, md5=$(md5sum "$REFERENCE" | cut -c1-32)"
}

arret_reel=$(docker inspect hadoop-worker1-1 --format '{{.State.FinishedAt}}' 2>/dev/null)

{
  echo "Test de panne : arret de worker1 (DataNode + NodeManager)"
  echo "worker1 arrete le $arret_reel"
  echo ""
  echo "=== 1. Etat initial ==="
  docker compose exec -T namenode hdfs fsck "$FICHIER" -files -blocks 2>/dev/null | sed -n '2,3p'
  echo ""
  echo "=== 2. Detection de la panne par le namenode ==="
} > "$RAPPORT"

delai=$(attendre 1)
arret_epoch=$(date -d "$arret_reel" +%s 2>/dev/null || echo 0)
detecte_epoch=$(date +%s)
{
  echo "namenode declare 1 seul datanode apres ${delai}s d'attente"
  echo "soit $((detecte_epoch - arret_epoch)) s apres l'arret reel du conteneur"
  docker compose exec -T namenode hdfs dfsadmin -report 2>/dev/null | grep "Live datanodes"
  echo ""
  echo "=== 3. Etat des blocs apres detection ==="
  docker compose exec -T namenode hdfs fsck "$FICHIER" -files -blocks 2>/dev/null | sed -n '2,3p'
  docker compose exec -T namenode hdfs fsck "$ENTREE" 2>/dev/null | tail -3
  echo ""
  echo "=== 4. Lecture du fichier apres detection, 5 fois ==="
} >> "$RAPPORT"

lire_cinq_fois >> "$RAPPORT" 2>&1

{
  echo ""
  echo "=== 5. Un job complet avec un seul ouvrier ==="
} >> "$RAPPORT"

debut=$(date +%s%3N)
lignes=$(docker compose exec -T namenode bash -c "
  hdfs dfs -rm -r -f $JOB > /dev/null 2>&1
  mapred streaming \
    -D mapreduce.job.name=job1_panne_$(date +%H%M%S) \
    -D mapreduce.job.reduces=2 \
    -files /projets/accidents/job1_jointure/mapper.py,/projets/accidents/job1_jointure/reducer.py \
    -input $ENTREE -output $JOB \
    -mapper 'python3 mapper.py' -reducer 'python3 reducer.py' > /dev/null 2>&1
  hdfs dfs -cat $JOB/part-* | wc -l
" 2>/dev/null | tr -d '[:space:]')
fin=$(date +%s%3N)

{
  echo "temps : $(( (fin - debut) / 1000 )) s (19,1 s avec 2 ouvriers)"
  echo "lignes jointes : $lignes (367 520 attendues)"
  echo ""
  echo "=== 6. Remise en service de worker1 ==="
} >> "$RAPPORT"

docker compose start worker1 > /dev/null 2>&1
delai=$(attendre 2)

{
  echo "2 datanodes de retour apres ${delai}s"
  docker compose exec -T namenode hdfs fsck "$FICHIER" -files -blocks 2>/dev/null | sed -n '2,3p'
  echo ""
  echo "=== 7. Controle apres recuperation, 5 fois ==="
} >> "$RAPPORT"

lire_cinq_fois >> "$RAPPORT" 2>&1

echo "termine a $(date '+%H:%M:%S')"
