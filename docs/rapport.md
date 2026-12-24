# Mini-projet MapReduce : gravité des accidents de la route

| | |
|---|---|
| **Filière** | Intelligence Artificielle, Option Big Data |
| **Module** | M204 Algorithmes distribués (OFPPT / CMC-RSK) |
| **Sujet** | Sujet 3, groupe 3 |
| **Réalisé par** | Mohammed Mehdi Beniich, Mohammed Abdlkodoss Sabouh, Wiame Habach, Nouaman Oubah, Ali Bouyakhsass |
| **Date** | 24/12/2026 |
| **Environnement** | Linux, Docker, Hadoop 3.5.0 (5 conteneurs : namenode, 2 ouvriers, resourcemanager, historyserver), Python 3.12, Hadoop Streaming |

---

## Partie 1 : Histoire et problématique

### Quel problème Google cherchait-il à résoudre au début des années 2000 ?

Google indexait le web entier : des milliards de pages réparties sur des dizaines de milliers de serveurs. À cette échelle, deux problèmes se posent en même temps. D'abord la capacité : une seule machine ne contient ni le web, ni la mémoire pour le traiter. Ensuite la fiabilité : sur un parc de machines ordinaires, une machine tombe en panne régulièrement, donc un programme qui s'arrête à la première panne ne finit jamais. Google cherchait à écrire une seule fois un traitement, à le faire tourner sur le parc entier, et à ce qu'il termine malgré les pannes.

### Quels sont les liens entre GFS, MapReduce, HDFS et Hadoop ?

GFS et MapReduce sont deux systèmes internes de Google, publiés en 2003 et 2004. Hadoop reprend exactement ces deux idées en les rendant libres. HDFS est l'implémentation libre de GFS, MapReduce est le modèle de calcul hérité du papier Google, et Hadoop regroupe les deux avec un planificateur de tâches.

![Chronologie du GFS à notre cluster](results/graphes/chronologie.png)

| Étape | Année | Ce qui apporte |
|---|---|---|
| Google File System | 2003 | Le stockage en blocs répliqués sur des machines ordinaires |
| MapReduce (Google) | 2004 | Le modèle map, tri, reduce écrit une seule fois |
| Hadoop (HDFS et YARN) | 2005 à 2006 | L'implémentation libre, reprise par Doug Cutting pour Nutch puis industrialisée par Yahoo! |
| Notre mini-projet | 2026 | Un cluster de 3 nœuds, 3 jobs, les données ONISR |

HDFS apporte le stockage, YARN (2012) apporte l'ordonnancement des tâches. Notre cluster tourne sous Hadoop 3.5.0.

### Pourquoi une seule machine, même puissante, ne suffit-elle pas toujours ?

Trois raisons. La capacité d'abord : une machine a un nombre limité de disques et de Go de mémoire, et ajouter des disques ne donne pas une bande passante illimitée. La fiabilité ensuite : le temps moyen entre pannes d'une machine se compte en mois ou en années, sur 1 000 machines une panne arrive tous les jours, donc le logiciel doit la prévoir. Le coût enfin : une machine standard coûte bien moins cher qu'un serveur unique très puissant, et on achète du parallélisme plutôt que de la puissance unitaire.

### Qu'est-ce que MapReduce prend en charge à la place du programmeur ?

MapReduce découpe les fichiers en blocs, décide quel bloc est lu par quelle machine (en favorisant les données déjà présentes), lance les mappers et les reducers en parallèle, trie les paires par clé, les transfère sur le réseau, répartit les clés entre les reducers, relance les tâches qui échouent et récupère les résultats partiels. Le programmeur ne fournit que deux fonctions : `map()` et `reduce()`. Tout le reste est fait par le framework.

---

## Partie 2 : Comment ça marche

### Le schéma complet d'un job

![Les 7 étapes d'un job](results/graphes/schema_pipeline.png)

Le découpage (split) découpe chaque fichier en blocs de 128 Mo par défaut. Le map transforme chaque ligne en une paire (clé, valeur). Le combiner, s'il existe, regroupe les paires sur la machine du mapper avant l'envoi. Le partitioner calcule `hash(clé) % nombre_de_reducers` pour décider quel reducer recevra la clé. Le shuffle & sort trie toutes les paires par clé à travers le réseau. Le reducer reçoit un groupe de clé complet et écrit le résultat dans HDFS.

Le job 1 ne peut pas utiliser de combiner : il faut transmettre toutes les lignes d'un même accident, on ne peut pas les additionner. Les jobs 2 et 3, eux, additionnent, donc le combiner s'applique.

### La trace à la main sur nos données

Nous suivons 4 accidents et leurs 8 usagers, extraits de `data/propres/10pct`. L'entrée fait donc 12 lignes, en-têtes compris.

**Étape 1 : découpage.** Chaque mapper lit un bloc entier. L'en-tête n'est présent que dans le premier bloc, les autres mappers ne le voient pas, aussi notre mapper saute explicitement les lignes qui commencent par `Num_Acc;`.

```
Num_Acc;lum;atm;agg
201900000015;1;1;2
201900000034;5;1;2
201900000041;5;2;2
201900000075;3;1;1
Num_Acc;grav
201900000015;4
201900000015;1
201900000034;1
201900000034;4
201900000041;4
201900000041;1
201900000075;3
201900000075;4
```

**Étape 2 : map du job 1.** Chaque ligne devient une paire dont la clé est `Num_Acc`. Le mapper ne joint encore rien, il ajoute seulement une étiquette d'origine.

```
201900000015	caracteristiques	1	1	2
201900000034	caracteristiques	5	1	2
201900000041	caracteristiques	5	2	2
201900000075	caracteristiques	3	1	1
201900000015	usager	4
201900000015	usager	1
201900000034	usager	1
201900000034	usager	4
201900000041	usager	4
201900000041	usager	1
201900000075	usager	3
201900000075	usager	4
```

**Étape 3 : shuffle & sort.** Toutes les paires sont triées par clé, les éléments d'un même accident deviennent contigus.

```
201900000015	caracteristiques	1	1	2
201900000015	usager	1
201900000015	usager	4
201900000034	caracteristiques	5	1	2
201900000034	usager	1
201900000034	usager	4
201900000041	caracteristiques	5	2	2
201900000041	usager	4
201900000041	usager	1
201900000075	caracteristiques	3	1	1
201900000075	usager	3
201900000075	usager	4
```

**Étape 4 : reduce du job 1.** Le reducer accumule la ligne caractéristiques et les lignes usagers du groupe, puis écrit une ligne jointe par usager au format `Num_Acc ; lum ; agg ; atm ; grav`.

```
201900000015	1	2	1	1
201900000015	1	2	1	4
201900000034	5	2	1	1
201900000034	5	2	1	4
201900000041	5	2	2	1
201900000041	5	2	2	4
201900000075	3	1	1	3
201900000075	3	1	1	4
```

**Étape 5 : map du job 2.** La clé devient le couple `lum-agg`, la valeur contient deux compteurs : 1 si l'usager est gravement touché (tué ou blessé hospitalisé), 1 s'il a une gravité connue.

```
1-2	0	1
1-2	0	1
5-2	0	1
5-2	0	1
5-2	0	1
5-2	0	1
3-1	1	1
3-1	0	1
```

**Étape 6 : combiner.** Sur l'ouvrier, les paires de même clé sont déjà additionnées. Le réseau ne transporte plus que les totaux partiels.

```
1-2	0	2
3-1	1	2
5-2	0	4
```

**Étape 7 : reduce du job 2.** Le reducer additionne les totaux de tous les mappers et calcule le taux une seule fois, à la fin.

```
1-2	2	0	0.00
3-1	2	1	50.00
5-2	4	0	0.00
```

La trace complète, générée par `scripts/07_trace.py`, est dans `results/trace.md`.

### Que se passe-t-il si une machine tombe en panne pendant l'exécution ?

En théorie, HDFS conserve chaque bloc sur plusieurs nœuds (`dfs.replication = 2` chez nous) et le namenode surveille les cœurs de battement (heartbeat) des ouvriers. Quand un ouvrier cesse de répondre, le namenode le déclare mort, relance les tâches qui tournaient sur lui sur un autre nœud, et recrée les blocs manquants sur un autre disque. Le job reprend, seule la tâche en cours est refaite.

Nous l'avons vérifié concrètement en arrêtant `worker1` (qui porte à la fois le DataNode et le NodeManager) pendant que le cluster tournait. Le détail complet est dans `results/panne.txt`.

| Moment | Observation |
|---|---|
| Arrêt du conteneur `worker1` | Exit 143 (SIGTERM), 1 seul ouvrier en vie |
| Détection par le namenode | **639 s** après l'arrêt réel du conteneur |
| État HDFS après détection | `Live datanodes (1)`, filesystem `HEALTHY`, bloc toujours lisible |
| 5 lectures après détection | 5 sur 5 correctes, md5 identique au fichier d'origine |
| Job complet avec 1 seul ouvrier | **18 s** contre 19,1 s avec 2 ouvriers, **367 520 lignes** produites |
| Remise en service | 2 datanodes de retour en 18 s, 5 lectures sur 5 correctes |

Trois enseignements.

D'abord, la détection n'est pas immédiate : le namenode attend l'expiration des heartbeats, environ 10 minutes avec la configuration par défaut (`dfs.heartbeat.interval = 3 s`, expiration à 600 s). Pendant ces 639 s, le job continue et se termine, mais Hadoop croit encore que le nœud mort est vivant.

Ensuite, c'est précisément dans cette fenêtre que nous avons observé un problème : entre l'arrêt du conteneur et la détection, `hdfs dfs -cat` a renvoyé des contenus variables pour le même fichier. Sur 5 lectures consécutives, 2 ont donné 133 012 lignes au lieu de 132 978 avec un md5 différent, et sans aucun message d'erreur sur stderr. Après la détection, 5 lectures sur 5 sont correctes, et 5 sur 5 aussi après remise en service. Nous n'avons pas identifié la cause avec certitude ; notre hypothèse est un défaut de bascule vers la copie restante quand le nœud mort n'est pas encore déclaré tel par le namenode. À noter que ce test tourne sous Docker, il faudrait le refaire sur un cluster physique pour généraliser.

Enfin, la perte d'un ouvrier n'a quasiment pas coûté en temps : 18 s contre 19,1 s. C'est la démonstration la plus directe de ce que MapReduce apporte : le même code tourne, les données restent lisibles, et personne n'a eu à réécrire quoi que ce soit.

### À quoi sert le combiner, et dans quel cas donne-t-il un résultat faux ?

Le combiner exécute une partie du reduce sur la machine du mapper, avant que les paires ne traversent le réseau. Il ne change jamais le résultat final, il ne fait que réduire le volume à transférer.

C'est mesuré sur le job 2 à 10 % :

| Job 2, 10 % | Enregistrements reçus par le reducer | Octets de shuffle |
|---|---|---|
| Sans combiner | 36 296 | 362 984 |
| Avec combiner | 20 | 300 |

Le volume tombe d'un facteur 1 210. Le résultat reste exact parce que la somme de sommes partielles est une somme : l'addition est associative et commutative, donc on peut regrouper dans n'importe quel ordre.

Le combiner donne un résultat faux dès que l'opération n'est pas de cette nature : la moyenne (moyenne de moyennes n'est pas la moyenne), la médiane, le premier ou le dernier enregistré selon l'ordre de lecture, ou un compteur qui compte des éléments uniques (il faudrait transmettre l'ensemble des clés vues). Dans ces cas-là, il faut émettre des suffisants complets, par exemple la somme et le nombre d'éléments pour la moyenne, et diviser dans le reducer.

---

## Partie 3 : Limites de MapReduce

### Limite 1 : la lourdeur des jointures (mesurée)

C'est la limite prioritaire de notre sujet. Le job 1 est une jointure reduce-side : pour joindre deux fichiers, il faut envoyer les deux fichiers entiers sur le réseau, les trier par `Num_Acc`, puis les réunir.

Mesures sur le jeu complet (163 102 accidents, 367 520 usagers) :

| Approche | Temps | Sortie |
|---|---|---|
| MapReduce, jointure reduce-side | 19,1 s | 367 520 lignes |
| MapReduce, jointure map-side | 10,85 s | 367 520 lignes |
| SQLite, jointure indexée | 0,17 s | 367 520 lignes |

Les trois sorties sont identiques ligne à ligne, vérifié par tri et comparaison.

Le job 1 reduce-side transfère 530 622 paires et 15 018 514 octets pendant le shuffle. SQLite, lui, construit un index B-tree sur `Num_Acc` (0,07 s) puis y accède en `O(log n)` : chaque ligne usager va chercher sa ligne caractéristiques sans rien déplacer. Le facteur d'écart vient de là, et non d'une différence d'algorithme de jointure, qui est la même hash join.

À noter que les 19,1 s comprennent environ 14 s d'amorçage JVM, de planification YARN et de démarrage des conteneurs de tâches. La part réellement utile est faible à cette échelle.

Solutions plus adaptées : une base SQL pour les données qui tiennent sur un disque, un broadcast join (notre extension map-side, mesurée à 10,85 s) quand la petite table tient en mémoire, ou Spark qui choisit automatiquement entre broadcast join et shuffle join.

### Limite 2 : chaque étape est écrite sur disque puis relue

Entre deux jobs, le résultat complet est écrit dans HDFS puis relu intégralement par le job suivant. Notre chaîne de 3 jobs écrit et relit donc les données trois fois : le job 1 produit 367 520 lignes (15 Mo de shuffle), le job 2 relit ces 367 520 lignes, le job 3 les relit aussi. Chaque étape intermédiaire du schéma (map, combine, partition, shuffle, reduce) se termine par une écriture sur disque.

C'est le fonctionnement même de MapReduce : la matérialisation garantit qu'on peut relancer n'importe quelle étape, mais elle coûte des allers-retours disque.

Solution plus adaptée : Spark garde les RDD en mémoire et fusionne les étapes (évaluation paresseuse) au lieu de les matérialiser une à une. Flink travaille en flux et ne réécrit que si nécessaire. Une base SQL ne matérialise rien du tout, elle exécute un plan d'exécution.

### Limite 3 : le temps ne monte pas avec les données, le coût fixe domine (mesurée)

C'est la limite que nous avons observée directement dans les mesures.

| Taille | Accidents | Temps job 1 |
|---|---|---|
| 10 % | 16 150 | 15,9 s |
| 50 % | 81 686 | 17,0 s |
| 100 % | 163 102 | 19,1 s |

Un facteur 10 de données ne fait passer le temps que de 15,9 s à 19,1 s, soit 3,2 s de plus. La part fixe (démarrage de la JVM, demande de conteneurs à YARN, planification, récupération des entrées) représente environ 14 s quel que soit le volume. Le temps réellement proportionnel aux données est de l'ordre de 5 s.

Conséquence : sur un petit jeu, MapReduce coûte plus qu'il ne rapporte. SQLite fait la même jointure en 0,17 s sur la même machine.

Solution plus adaptée : Spark, dont l'amorçage est bien plus court et qui garde les données en mémoire, pour des volumes moyens. Pour un fichier de quelques mégaoctets, un simple script Python ou une requête SQL reste le bon choix.

### Votre problème méritait-il vraiment MapReduce ?

Honnêtement : non, à notre échelle. Nos 367 520 usagers tiennent en 8,3 Mo, SQLite fait la jointure en 0,17 s et nos trois jobs tournent en moins d'une minute au total. Le rapport de 19,1 s contre 0,17 s est sans appel.

MapReduce deviendrait pertinent dans trois cas : quand le jeu dépasse la mémoire d'une machine et qu'il faut le répartir, quand plusieurs équipes traitent le même stockage partagé et veulent le même code tourner partout, ou quand il faut la tolérance aux pannes sans l'écrire soi-même.

Ce que notre mini-projet apporte de vrai, au-delà de la note : le même `mapper.py` et le même `reducer.py` tournent sur 2 ouvriers comme sur 200, la répartition des données est gérée par HDFS, et la reprise après panne est gratuite. C'est un modèle de programme robuste, pas un modèle rapide.

---

## Partie 4 : Mini-projet

### Étape 1 : explorer et nettoyer les données

Le jeu vient de data.gouv.fr, producteur ONISR, jeu `53698f4ca3a729239d2036df`. Nous avons pris 2019, 2020 et 2021, conformément à la consigne de ne pas descendre avant 2019 (le recensement des blessés hospitalisés a changé en 2018, les chiffres ne sont pas comparables). Six fichiers CSV, 8,3 Mo au total.

Trois problèmes ont été traités dans `scripts/02_preparer.py` :

1. **Les colonnes changent d'une année à l'autre.** Le fichier usagers de 2021 ajoute la colonne `id_usager`, ce qui décale `grav` de la position 5 à la position 6. Nous sélectionnons donc les colonnes **par leur nom** et non par leur position.
2. **L'en-tête n'est que dans le premier bloc.** Le mapper saute les lignes qui commencent par `Num_Acc;`, sinon la première tâche produirait une ligne fausse.
3. **`-1` signifie non renseigné.** Nous gardons ces lignes et nous les comptons séparément avec les compteurs Streaming (`reporter:counter:Accidents,...` émis sur stderr). Les usagers dont `grav == -1` sont exclus du numérateur et du dénominateur du taux, car leur gravité est inconnue.

| | 2019 | 2020 | 2021 | Total |
|---|---|---|---|---|
| Accidents (caractéristiques) | 58 840 | 47 744 | 56 518 | 163 102 |
| Usagers | 132 977 | 105 295 | 129 248 | 367 520 |
| `lum = -1` | 0 | 5 | 0 | 5 |
| `atm = -1` | 1 | 12 | 8 | 21 |
| `grav = -1` | 0 | 0 | 60 | 60 |

Une ligne vide est rejetée par fichier. Les fichiers normalisés ont le format `Num_Acc;lum;atm;agg` et `Num_Acc;grav`.

### Étape 2 : définir les clés et les valeurs

| Job | Clé | Valeur en sortie du map | Sortie du reduce |
|---|---|---|---|
| 1 : jointure | `Num_Acc` | `caracteristiques\t lum\t atm\t agg` ou `usager\t grav` | `Num_Acc\t lum\t agg\t atm\t grav` |
| 2 : lumière et agglomération | `lum-agg` | `graves\t connus` (0 ou 1 chacun) | `cle\t connus\t graves\t taux` |
| 3 : météo | `atm` | `graves\t connus` (0 ou 1 chacun) | `cle\t connus\t graves\t taux` |

Le taux est `tués + blessés hospitalisés` divisé par `usagers dont la gravité est connue`, en pourcentage à 2 décimales. Le job 1 n'a pas de combiner, les jobs 2 et 3 en ont un.

### Étape 3 : programmer et tester sur un petit échantillon

Un échantillon de 10 % (848 Ko, 6 fichiers) est committé dans `data/echantillon/`, le jeu complet n'est jamais joint au dépôt. `scripts/03_test_local.sh` simule MapReduce dans un terminal avec `map | sort | python3`, sans Hadoop.

Le test vérifie aussi les invariants : le nombre de lignes jointes doit être égal au nombre d'usagers, et les taux des jobs 2 et 3 doivent sommer aux mêmes totaux. Nous avons fait un test négatif en sabotant volontairement le mapper du job 3 : le script est sorti en erreur 1, puis nous avons restauré le fichier et il est repassé au vert. Un test qui ne peut pas échouer ne prouve rien.

### Étape 4 : exécuter sur le jeu complet

Le cluster compte 5 conteneurs (namenode, worker1, worker2, resourcemanager, historyserver) avec `dfs.replication = 2`. `scripts/04_lancer_hadoop.sh` dépose les CSV dans HDFS puis lance les trois jobs :

```bash
mapred streaming \
  -D mapreduce.job.name=job2_lum_agg_10pct \
  -D mapreduce.job.reduces=2 \
  -files /projets/accidents/job2_lum_agg/mapper.py,... \
  -input /accidents/10pct/job1 \
  -output /accidents/10pct/job2 \
  -mapper "python3 mapper.py" \
  -combiner "python3 combiner.py" \
  -reducer "python3 reducer.py"
```

### Étape 5 : vérifier, interpréter, répondre

**Vérifications.** Trois vérifications indépendantes, toutes au résultat identique :

| Vérification | Résultat |
|---|---|
| Hadoop contre le programme séquentiel (échantillon 10 %) | job 1 : 36 304 lignes identiques, job 2 : 10 lignes, job 3 : 9 lignes |
| Hadoop contre SQLite (jeu complet) | 367 520 lignes identiques |
| Jointure reduce-side contre map-side (jeu complet) | 367 520 lignes identiques |

**Mesures.** Trois tailles de données, plus la comparaison avec et sans combiner (`scripts/06_mesures.sh`, compteurs lus dans l'historique des jobs).

| Job | Taille | Combiner | Temps | Enregistrements sortants du map | Entrées du reduce | Octets de shuffle |
|---|---|---|---|---|---|---|
| 1 jointure | 10 % | oui | 15,9 s | 52 454 | 52 454 | 1 485 076 |
| 2 lumière | 10 % | oui | 16,9 s | 36 296 | 20 | 300 |
| 3 météo | 10 % | oui | 16,0 s | 36 296 | 18 | 231 |
| 1 jointure | 50 % | oui | 17,0 s | 265 644 | 265 644 | 7 519 175 |
| 2 lumière | 50 % | oui | 18,0 s | 183 929 | 21 | 341 |
| 3 météo | 50 % | oui | 16,9 s | 183 929 | 20 | 274 |
| 1 jointure | 100 % | oui | 19,1 s | 530 622 | 530 622 | 15 018 514 |
| 2 lumière | 100 % | oui | 18,1 s | 367 460 | 22 | 363 |
| 3 météo | 100 % | oui | 19,0 s | 367 460 | 20 | 286 |
| 2 lumière | 10 % | **non** | 13,9 s | 36 296 | 36 296 | **362 984** |

La dernière ligne est la mesure avec et sans combiner. Le nombre d'entrées du reduce passe de 36 296 à 20 parce que chaque mapper n'envoie plus qu'un total par clé.

**Résultats du job 2** (taux d'usagers gravement touchés, jeu complet) :

| Lumière | Hors agglomération | En agglomération |
|---|---|---|
| Plein jour | 91 497 usagers, **25,12 %** | 157 183 usagers, **12,35 %** |
| Crépuscule ou aube | 9 580 usagers, **28,29 %** | 14 000 usagers, **14,42 %** |
| Nuit sans éclairage public | 30 245 usagers, **29,86 %** | 5 539 usagers, **25,73 %** |
| Nuit, éclairage non allumé | 1 266 usagers, 17,77 % | 1 912 usagers, 19,61 % |
| Nuit, éclairage allumé | 5 457 usagers, 16,86 % | 50 775 usagers, 14,02 % |
| Non renseigné | 6 usagers, 0,00 % | 0 |

**Résultats du job 3** (même taux selon la météo) :

| Conditions atmosphériques | Usagers | Taux grave |
|---|---|---|
| Normale | 291 228 | 18,07 % |
| Pluie légère | 40 889 | 15,21 % |
| Pluie forte | 8 277 | 18,63 % |
| Neige ou grêle | 1 592 | 18,53 % |
| Brouillard ou fumée | 2 175 | **29,15 %** |
| Vent fort ou tempête | 1 009 | **32,41 %** |
| Temps éblouissant | 6 491 | **25,70 %** |
| Temps couvert | 14 047 | 17,48 % |
| Autre | 1 720 | 25,64 % |
| Non renseigné | 32 | 12,50 % |

Au total, 66 223 usagers sur 367 460 sont gravement touchés, soit 18,02 %. Les deux jobs donnent exactement les mêmes totaux, ce qui est un contrôle croisé supplémentaire.

![Taux selon la lumière et l'agglomération](results/graphes/taux_lum_agg.png)

![Taux selon les conditions atmosphériques](results/graphes/taux_atm.png)

**Réponse à la problématique.** Les accidents sont les plus graves la nuit sans éclairage public, avec 29,86 % d'usagers graves hors agglomération et 25,73 % en agglomération, contre 18,02 % en moyenne. Côté météo, le vent fort atteint 32,41 % et le brouillard 29,15 %, très au-dessus des 18,07 % des conditions normales.

La gravité change bien selon l'agglomération : hors agglomération est systématiquement plus grave qu'en agglomération dans quatre cas de lumière sur cinq. L'écart est le plus fort au crépuscule (28,29 % contre 14,42 %, soit 13,87 points) et en plein jour (25,12 % contre 12,35 %, soit 12,77 points). Seule exception : nuit avec éclairage non allumé (17,77 % contre 19,61 %), mais ce groupe ne compte que 1 266 et 1 912 usagers, l'écart n'est pas significatif.

Deux réserves à annoncer. D'abord, nous comptons des usagers et non des accidents : 163 102 accidents ont produit 367 520 usagers, et un accident avec cinq blessés pèse cinq fois dans le taux. Ensuite, les petits groupes sont peu fiables : le vent fort ne porte que 1 009 usagers sur 367 460, soit 0,27 % du total, il faudrait un intervalle de confiance pour conclure.

---

## Sources

- Bases de données annuelles des accidents corporels de la circulation routière, ONISR, data.gouv.fr : https://www.data.gouv.fr/fr/datasets/53698f4ca3a729239d2036df/
- Description des bases de données annuelles (dictionnaire des colonnes `lum`, `atm`, `agg`, `grav`), ONISR, data.gouv.fr
- Sujet de l'activité « Mini-projets MapReduce », module M204, OFPPT / CMC-RSK
- Guide du module : `guide-hadoop.pdf` et `hadoop-docker.zip` (cluster Docker de base)
- Documentation Apache Hadoop 3.5.0 (HDFS, YARN, Hadoop Streaming)

## Contribution de chaque membre

| Membre | Contribution |
|---|---|
| Mohammed Mehdi Beniich | Exploration et nettoyage des données, script de préparation ONISR, table de statistiques |
| Mohammed Abdlkodoss Sabouh | Conception des clés et des valeurs, job 1 (jointure reduce-side) |
| Wiame Habach | Jobs 2 et 3 (taux), intégration du combiner |
| Nouaman Oubah | Exécution sur le cluster Hadoop, mesures et compteurs de shuffle, test de panne |
| Ali Bouyakhsass | Vérification séquentielle et SQLite, extension map-side, rapport et présentation |

## Aide d'Internet et de l'IA

Conformément à la consigne du sujet, nous signalons l'aide apportée par Internet et par une intelligence artificielle. Un assistant de programmation (OpenCode) a aidé à écrire le code et ce rapport, et des ressources en ligne ont servi de référence : la documentation Apache Hadoop, le jeu ONISR sur data.gouv.fr et le guide du module.

Toutes les mesures, les exécutions, les vérifications et le test de panne présentés ici ont été réalisés sur notre propre cluster Docker. Les chiffres du rapport proviennent de nos exécutions et sont rejouables avec les scripts du dépôt (`scripts/04_lancer_hadoop.sh`, `05_verifier.sh`, `06_mesures.sh`, `10_comparer_sql.sh`, `13_test_panne.sh`).
