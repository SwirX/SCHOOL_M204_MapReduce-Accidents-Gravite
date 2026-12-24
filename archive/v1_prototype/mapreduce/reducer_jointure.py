#!/usr/bin/env python3
import sys


def compteur(nom):
    sys.stderr.write(f"reporter:counter:Qualite,{nom},1\n")


def ecrire(num_acc, accident, usagers):
    if accident is None:
        if usagers:
            compteur("usagers_sans_accident")
        return
    if not usagers:
        compteur("accidents_sans_usager")
        return
    lum, agg, atm = accident
    for i, grav in enumerate(usagers):
        premier = 1 if i == 0 else 0
        print(f"{num_acc}\t{lum}\t{agg}\t{atm}\t{grav}\t{premier}")


def main():
    cle_courante, accident, usagers = None, None, []
    for ligne in sys.stdin:
        cle, valeur = ligne.rstrip("\n").split("\t", 1)
        if cle != cle_courante:
            if cle_courante is not None:
                ecrire(cle_courante, accident, usagers)
            cle_courante, accident, usagers = cle, None, []
        etiquette, *donnees = valeur.split(",")
        if etiquette == "A":
            accident = donnees
        else:
            usagers.append(donnees[0])
    if cle_courante is not None:
        ecrire(cle_courante, accident, usagers)


if __name__ == "__main__":
    main()
