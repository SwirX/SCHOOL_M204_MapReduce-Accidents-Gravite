import sys


def compteur(nom_compteur):
    print(f"reporter:counter:Accidents,{nom_compteur},1", file=sys.stderr)


def ecrire_lignes_jointes():
    if numero_accident is None:
        return
    if caracteristiques is None:
        compteur("UsagersSansCaracteristiques")
        return
    if not usagers:
        compteur("AccidentsSansUsager")
        return
    lum, atm, agg = caracteristiques
    for gravite in usagers:
        print(f"{numero_accident}\t{lum}\t{agg}\t{atm}\t{gravite}")


numero_accident = None
caracteristiques = None
usagers = []

for ligne_brute in sys.stdin:
    champs = ligne_brute.rstrip("\r\n").split("\t")
    if len(champs) < 2:
        compteur("ValeursMalFormees")
        continue
    if champs[0] != numero_accident:
        ecrire_lignes_jointes()
        numero_accident, caracteristiques, usagers = champs[0], None, []
    if champs[1] == "caracteristiques" and len(champs) == 5:
        caracteristiques = (champs[2], champs[3], champs[4])
    elif champs[1] == "usager" and len(champs) == 3:
        usagers.append(champs[2])
    else:
        compteur("ValeursMalFormees")

ecrire_lignes_jointes()
