#!/usr/bin/env python3
import glob
import sys


def charger_accidents():
    accidents = {}
    for chemin in sorted(glob.glob("caract-*.csv")):
        with open(chemin, encoding="utf-8") as flux:
            for ligne in flux:
                if ligne.startswith("Num_Acc;"):
                    continue
                numero, lum, atm, agg = ligne.rstrip("\n").split(";")
                accidents[numero] = (lum, atm, agg)
    return accidents


def main():
    accidents = charger_accidents()
    for ligne in sys.stdin:
        if ligne.startswith("Num_Acc;"):
            continue
        numero, gravite = ligne.rstrip("\n").split(";")
        if numero not in accidents:
            continue
        lum, atm, agg = accidents[numero]
        print(f"{numero}\t{lum}\t{agg}\t{atm}\t{gravite}")


if __name__ == "__main__":
    main()
