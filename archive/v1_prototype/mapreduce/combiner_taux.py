#!/usr/bin/env python3
import sys


def main():
    cle_courante = None
    total = [0, 0, 0, 0]
    for ligne in sys.stdin:
        cle, valeur = ligne.rstrip("\n").split("\t", 1)
        if cle != cle_courante:
            if cle_courante is not None:
                print(f"{cle_courante}\t{','.join(map(str, total))}")
            cle_courante, total = cle, [0, 0, 0, 0]
        total = [t + int(v) for t, v in zip(total, valeur.split(","))]
    if cle_courante is not None:
        print(f"{cle_courante}\t{','.join(map(str, total))}")


if __name__ == "__main__":
    main()
