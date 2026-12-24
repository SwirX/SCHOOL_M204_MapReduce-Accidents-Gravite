#!/usr/bin/env python3
import csv
import sys


def compteur(nom):
    sys.stderr.write(f"reporter:counter:Qualite,{nom},1\n")


def main():
    for ligne in sys.stdin:
        ligne = ligne.strip()
        if not ligne:
            continue
        champs = [c.strip() for c in next(csv.reader([ligne], delimiter=";"))]
        if not champs[0].isdigit():
            compteur("en_tetes_ignores")
            continue
        if len(champs) not in (15, 16):
            compteur("lignes_mal_formees")
            continue
        num_acc = champs[0]
        if ":" in champs[4]:
            lum, agg, atm = champs[5], champs[8], champs[10]
            print(f"{num_acc}\tA,{lum},{agg},{atm}")
        else:
            grav = champs[5] if len(champs) == 15 else champs[6]
            print(f"{num_acc}\tU,{grav}")


if __name__ == "__main__":
    main()
