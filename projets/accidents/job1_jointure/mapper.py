import sys

for ligne_brute in sys.stdin:
    champs = ligne_brute.rstrip("\r\n").split(";")
    if champs[0] == "Num_Acc":
        continue
    if len(champs) == 4:
        numero_accident, lum, atm, agg = champs
        print(f"{numero_accident}\tcaracteristiques\t{lum}\t{atm}\t{agg}")
    elif len(champs) == 2:
        numero_accident, gravite = champs
        print(f"{numero_accident}\tusager\t{gravite}")
    else:
        print("reporter:counter:Accidents,LignesMalFormees,1", file=sys.stderr)
