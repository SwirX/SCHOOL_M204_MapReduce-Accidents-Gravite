#!/usr/bin/env python3
import sys


def ecrire(cle, total):
    tues, hospitalises, connus, accidents = total
    taux = 100 * (tues + hospitalises) / connus if connus else 0.0
    print(f"{cle}\t{accidents}\t{connus}\t{tues}\t{hospitalises}\t{taux:.4f}")


def main():
    cle_courante = None
    total = [0, 0, 0, 0]
    for ligne in sys.stdin:
        cle, valeur = ligne.rstrip("\n").split("\t", 1)
        if cle != cle_courante:
            if cle_courante is not None:
                ecrire(cle_courante, total)
            cle_courante, total = cle, [0, 0, 0, 0]
        total = [t + int(v) for t, v in zip(total, valeur.split(","))]
    if cle_courante is not None:
        ecrire(cle_courante, total)


if __name__ == "__main__":
    main()
