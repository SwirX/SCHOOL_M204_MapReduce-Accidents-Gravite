import sys

for ligne_brute in sys.stdin:
    champs = ligne_brute.rstrip("\r\n").split("\t")
    if len(champs) != 5:
        print("reporter:counter:Accidents,LignesMalFormees,1", file=sys.stderr)
        continue

    _, lum, agg, _, gravite = champs
    if gravite == "-1":
        print("reporter:counter:Accidents,GraviteNonRenseignee,1", file=sys.stderr)
        continue
    if lum == "-1" or agg == "-1":
        print("reporter:counter:Accidents,LumAggNonRenseignee,1", file=sys.stderr)

    gravement_touche = 1 if gravite in ("2", "3") else 0
    print(f"{lum}-{agg}\t{gravement_touche}\t1")
