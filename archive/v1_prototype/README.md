# Gravité des accidents de la route

Projet MapReduce du module **M204 - Algorithmes distribués** (OFPPT / CMC-RSK, Groupe 3).

Le projet analyse les accidents corporels de la route en France (données ONISR 2019 à 2025) avec Python et Hadoop Streaming. L'objectif est de répondre à la question :

> Dans quelles conditions de lumière et de météo les accidents sont-ils les plus graves, et cela change-t-il en agglomération ?

## Membres du groupe

- Mohammed Mehdi Beniich
- Mohammed Abdlkodoss Sabouh
- Wiame Habach
- Nouaman Oubah
- Ali Bouyakhsass

## Pipeline MapReduce

Le traitement est découpé en trois jobs :

1. **Jointure accidents / usagers** (`mapper_jointure.py`, `reducer_jointure.py`)
   - Clé : `Num_Acc`
   - Étiquette `A` pour une ligne accident (`caracteristiques_*.csv`), `U` pour une ligne usager (`usagers_*.csv`)
   - Produit une ligne par usager avec `lum`, `agg`, `atm`, `grav` et l'indicateur `premier` (1 pour le premier usager d'un accident)
2. **Taux par lumière** (`mapper_taux.py lum`, `combiner_taux.py`, `reducer_taux.py`)
   - Compteurs : tués (`grav=2`), hospitalisés (`grav=3`), gravité connue (`grav` dans 1 à 4), accidents (`premier`)
   - Clés `lum|agg` et `lum|T` (total)
3. **Taux par météo** (`mapper_taux.py atm`, `combiner_taux.py`, `reducer_taux.py`)
   - Même principe avec la colonne `atm`

Taux calculé : `(tués + hospitalisés) / usagers de gravité connue × 100`.

## Structure du dépôt

```text
.
├── data/
│   └── echantillon/          # Jeu réduit pour les tests locaux
├── docs/
│   └── presentation.html     # Présentation du projet et du code
├── mapreduce/
│   ├── mapper_jointure.py
│   ├── reducer_jointure.py
│   ├── mapper_taux.py
│   ├── combiner_taux.py
│   ├── reducer_taux.py
│   ├── sequentiel.py         # Implémentation de référence sans MapReduce
│   ├── echantillonner.py     # Échantillonnage déterministe par accident
│   ├── test_local.sh         # Simulation locale map | sort | reduce
│   └── lancer_hadoop.sh      # Exécution des trois jobs sur Hadoop
├── resultats/                # Sorties générées (non versionnées)
├── Makefile
├── LICENSE
└── README.md
```

## Prérequis

- Python 3.10 ou plus récent (bibliothèque standard uniquement)
- Hadoop 3.5.0 avec Hadoop Streaming pour l'exécution distribuée
- Bash

## Données

Les fichiers ONISR complets (environ 137 Mo) ne sont pas versionnés. Placer les CSV dans `data/brut/` avant l'exécution Hadoop ou l'échantillonnage.

Le dossier `data/echantillon/` contient quelques lignes réelles issues de la présentation pour vérifier le pipeline sans Hadoop.

Pour créer un échantillon à partir des données complètes :

```bash
python3 mapreduce/echantillonner.py data/brut data/echantillon 100
```

Le tirage utilise `crc32(Num_Acc)`, donc un accident et tous ses usagers sont conservés ensemble.

## Vérification locale

Le script local enchaîne les programmes avec `sort` à la place du shuffle Hadoop et compare le résultat au programme séquentiel :

```bash
./mapreduce/test_local.sh
```

Sortie attendue sur l'échantillon :

```text
lum : identique au programme séquentiel (4 clés)
atm : identique au programme séquentiel (3 clés)
```

Les fichiers générés sont écrits dans `resultats/`.

## Exécution sur Hadoop

```bash
export HADOOP_STREAMING_JAR=/usr/local/hadoop/share/hadoop/tools/lib/hadoop-streaming-3.5.0.jar
./mapreduce/lancer_hadoop.sh data/brut /user/$USER/accidents
```

Pour activer le combiner sur les jobs 2 et 3 :

```bash
COMBINER=avec ./mapreduce/lancer_hadoop.sh data/brut /user/$USER/accidents
```

Récupérer les sorties :

```bash
hadoop fs -getmerge /user/$USER/accidents/job2_lum resultats/lum.tsv
hadoop fs -getmerge /user/$USER/accidents/job3_atm resultats/atm.tsv
```

## Résultats principaux

- La nuit sans éclairage public présente le taux de gravité le plus élevé (28,35 %), contre 17,17 % en plein jour.
- Le vent fort ou la tempête (29,82 %) et le brouillard (25,81 %) sont les conditions météo les plus graves.
- La gravité est nettement plus élevée hors agglomération qu'en agglomération.
- Avec 137 Mo, Hadoop est environ trois fois plus lent que le programme séquentiel ; MapReduce devient intéressant lorsque les données dépassent la capacité d'une machine.

## Licence

Distribué sous licence MIT. Voir `LICENSE`.
