#!/usr/bin/env python3
import sys
from pathlib import Path


def charger_caracteristiques(dossier):
    caracteristiques = {}
    for chemin in sorted(dossier.glob("caract-*.csv")):
        with open(chemin, encoding="utf-8") as flux:
            for ligne in flux:
                if ligne.startswith("Num_Acc;"):
                    continue
                numero, lum, atm, agg = ligne.rstrip("\n").split(";")
                caracteristiques[numero] = (lum, atm, agg)
    return caracteristiques


def iterer_usagers(dossier):
    for chemin in sorted(dossier.glob("usagers-*.csv")):
        with open(chemin, encoding="utf-8") as flux:
            for ligne in flux:
                if ligne.startswith("Num_Acc;"):
                    continue
                yield ligne.rstrip("\n").split(";")


def produire_jointure(dossier_propres):
    caracteristiques = charger_caracteristiques(dossier_propres)
    for numero, gravite in iterer_usagers(dossier_propres):
        if numero not in caracteristiques:
            print(f"usager sans caracteristiques: {numero}", file=sys.stderr)
            continue
        lum, atm, agg = caracteristiques[numero]
        print(f"{numero}\t{lum}\t{agg}\t{atm}\t{gravite}")


def calculer_taux(fichier_jointure, nature_cle):
    usagers_connus = {}
    gravement_touches = {}
    with open(fichier_jointure, encoding="utf-8") as flux:
        for ligne in flux:
            _, lum, agg, atm, gravite = ligne.rstrip("\n").split("\t")
            if gravite == "-1":
                continue
            cle = f"{lum}-{agg}" if nature_cle == "lum_agg" else atm
            usagers_connus[cle] = usagers_connus.get(cle, 0) + 1
            if gravite in ("2", "3"):
                gravement_touches[cle] = gravement_touches.get(cle, 0) + 1

    for cle in sorted(set(usagers_connus) | set(gravement_touches)):
        connus = usagers_connus.get(cle, 0)
        graves = gravement_touches.get(cle, 0)
        taux_pourcent = 100 * graves / connus if connus else 0.0
        print(f"{cle}\t{connus}\t{graves}\t{taux_pourcent:.2f}")


def main():
    commande = sys.argv[1]
    if commande == "jointure":
        produire_jointure(Path(sys.argv[2]))
    elif commande in ("lum_agg", "atm"):
        calculer_taux(Path(sys.argv[2]), commande)
    else:
        sys.exit(f"commande inconnue: {commande} (attendu: jointure, lum_agg, atm)")


if __name__ == "__main__":
    main()
