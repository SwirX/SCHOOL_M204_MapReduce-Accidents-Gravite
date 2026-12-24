#!/usr/bin/env python3
import sys


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("lum", "atm"):
        sys.stderr.write("usage: mapper_taux.py lum|atm\n")
        sys.exit(1)
    colonne = {"lum": 1, "atm": 3}[sys.argv[1]]
    for ligne in sys.stdin:
        champs = ligne.rstrip("\n").split("\t")
        if len(champs) != 6:
            continue
        condition, grav, agg, premier = champs[colonne], champs[4], champs[2], champs[5]
        if condition == "-1" or agg == "-1":
            sys.stderr.write("reporter:counter:Qualite,condition_inconnue,1\n")
            continue
        tue = 1 if grav == "2" else 0
        hospitalise = 1 if grav == "3" else 0
        connu = 1 if grav in ("1", "2", "3", "4") else 0
        valeur = f"{tue},{hospitalise},{connu},{premier}"
        print(f"{condition}|{agg}\t{valeur}")
        print(f"{condition}|T\t{valeur}")


if __name__ == "__main__":
    main()
