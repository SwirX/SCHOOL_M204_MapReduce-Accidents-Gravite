#!/usr/bin/env python3
import csv
import glob
import os
import sys


def lire(dossier, motif):
    for chemin in sorted(glob.glob(os.path.join(dossier, motif))):
        with open(chemin, newline="", encoding="utf-8-sig") as fichier:
            for ligne in csv.DictReader(fichier, delimiter=";"):
                yield ligne


def main():
    dossier, nom_colonne = sys.argv[1], sys.argv[2]
    colonne = {"lum": "lum", "atm": "atm"}[nom_colonne]
    accidents = {}
    for l in lire(dossier, "car*.csv"):
        accidents[l.get("Num_Acc") or l["Accident_Id"]] = (l[colonne].strip(), l["agg"].strip())
    sommes = {}
    vus = set()
    for l in lire(dossier, "usagers*.csv"):
        num, grav = l["Num_Acc"], l["grav"].strip()
        if num not in accidents:
            continue
        condition, agg = accidents[num]
        if condition == "-1" or agg == "-1":
            continue
        nouveau = num not in vus
        vus.add(num)
        for cle in (f"{condition}|{agg}", f"{condition}|T"):
            s = sommes.setdefault(cle, [0, 0, 0, 0])
            s[0] += grav == "2"
            s[1] += grav == "3"
            s[2] += grav in ("1", "2", "3", "4")
            s[3] += nouveau
    for cle in sorted(sommes):
        s = sommes[cle]
        taux = 100 * (s[0] + s[1]) / s[2] if s[2] else 0.0
        print(f"{cle}\t{s[3]}\t{s[2]}\t{s[0]}\t{s[1]}\t{taux:.4f}")


if __name__ == "__main__":
    main()
