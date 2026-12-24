# Trace d'une exécution à la main

Entrée : 4 accidents (fichier caractéristiques) et leurs usagers, extraits de `data/propres/10pct`.

### Étape 1 — Découpage (splits)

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

Les fichiers sont découpés en blocs ; chaque mapper lit un bloc entier. Les lignes d'en-tête sont sautées par le mapper.

### Étape 2 — Map (job 1)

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

Chaque ligne devient une paire (clé = Num_Acc, valeur = origine + champs). Le mapper ne joint encore rien.

### Étape 3 — Shuffle & sort

```
201900000015	caracteristiques	1	1	2
201900000015	usager	1
201900000015	usager	4
201900000034	caracteristiques	5	1	2
201900000034	usager	1
201900000034	usager	4
201900000041	caracteristiques	5	2	2
201900000041	usager	1
201900000041	usager	4
201900000075	caracteristiques	3	1	1
201900000075	usager	3
201900000075	usager	4
```

Hadoop trie toutes les paires par clé : les éléments d'un même accident se retrouvent contigus, prêts pour le reducer.

### Étape 4 — Reduce (job 1) : la jointure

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

Le reducer accumule la ligne caractéristiques et les lignes usagers du groupe, puis écrit une ligne jointe par usager.

### Étape 5 — Map (job 2)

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

Clé = couple (lum, agg) ; valeur = (1 si gravement touché, 1 usager de gravité connue).

### Étape 6 — Combiner (job 2)

```
1-2	0	2
3-1	1	2
5-2	0	4
```

Le combiner regroupe déjà sur l'ouvrier : moins de paires traversent le réseau. La somme de sommes partielles reste exacte.

### Étape 7 — Reduce (job 2) : les taux

```
1-2	2	0	0.00
3-1	2	1	50.00
5-2	4	0	0.00
```

Le reducer final additionne les totaux et calcule le taux en pourcentage (`graves / connus × 100`).

