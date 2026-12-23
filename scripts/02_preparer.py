#!/usr/bin/env python3

import csv
import hashlib
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_BRUT = RACINE / "data" / "brut"
DOSSIER_PROPRE = RACINE / "data" / "propres"
DOSSIER_RESULTATS = RACINE / "results"

COLONNES_CARACTERISTIQUES = ("Num_Acc", "lum", "atm", "agg")
COLONNES_USAGERS = ("Num_Acc", "grav")
ECHANTILLONS = (("plein", 100), ("10pct", 10), ("50pct", 50))


class Statistiques:
    def __init__(self):
        self.valeurs = {}

    def ajouter(self, nom, quantite=1):
        self.valeurs[nom] = self.valeurs.get(nom, 0) + quantite

    def noter(self, nom, valeur):
        self.valeurs[nom] = valeur


def localiser_fichier_brut(annee, nature):
    motif = "usagers" if nature == "usagers" else "ristiques"
    candidats = sorted(DOSSIER_BRUT.glob(f"*{motif}*{annee}*.csv"))
    if not candidats:
        sys.exit(f"Aucun fichier {nature} {annee} dans {DOSSIER_BRUT} - lancez 01_telecharger.sh")
    return candidats[0]


def trouver_positions_colonnes(entete, colonnes_requises):
    noms = [nom.strip().lower() for nom in entete]
    positions = {}
    for colonne in colonnes_requises:
        if colonne.lower() not in noms:
            sys.exit(f"Colonne {colonne} absente de {entete}")
        positions[colonne] = noms.index(colonne.lower())
    return positions


def est_selectionne(numero_accident, pourcentage):
    hachage = int(hashlib.md5(numero_accident.encode()).hexdigest()[:8], 16)
    return hachage % 100 < pourcentage


def convertir_fichier_brut(annee, nature, fichiers_sortie, statistiques):
    colonnes_requises = (
        COLONNES_CARACTERISTIQUES if nature == "caract" else COLONNES_USAGERS
    )
    prefixe = "caract" if nature == "caract" else "usagers"
    fichier = localiser_fichier_brut(annee, nature)

    with open(fichier, encoding="utf-8-sig", newline="") as flux:
        lecteur = csv.reader(flux, delimiter=";", quotechar='"')
        entete = next(lecteur, None)
        if entete is None:
            return
        positions = trouver_positions_colonnes(entete, colonnes_requises)
        statistiques.noter(f"{prefixe}_{annee}_entete", ",".join(entete))

        lignes_conservees = 0
        for champs in lecteur:
            if not champs or all(champ.strip() == "" for champ in champs):
                statistiques.ajouter(f"{prefixe}_{annee}_ligne_vide")
                continue
            if max(positions.values()) >= len(champs):
                statistiques.ajouter(f"{prefixe}_{annee}_ligne_incomplete")
                continue

            valeurs = [champs[positions[colonne]].strip() for colonne in colonnes_requises]
            numero_accident = valeurs[0]
            if not numero_accident:
                statistiques.ajouter(f"{prefixe}_{annee}_numero_vide")
                continue
            if nature == "usagers" and valeurs[1] == "":
                statistiques.ajouter(f"{prefixe}_{annee}_gravite_vide")
                continue
            if nature == "caract" and any(valeur == "" for valeur in valeurs[1:]):
                statistiques.ajouter(f"{prefixe}_{annee}_champ_vide")
                continue

            for nom_echantillon, pourcentage in ECHANTILLONS:
                if nom_echantillon == "plein" or est_selectionne(numero_accident, pourcentage):
                    fichiers_sortie[(nom_echantillon, prefixe, annee)].write(
                        ";".join(valeurs) + "\n"
                    )
            lignes_conservees += 1

            if nature == "usagers" and valeurs[1] == "-1":
                statistiques.ajouter(f"gravite_non_renseignee_{annee}")
            if nature == "caract":
                for colonne, valeur in zip(colonnes_requises[1:], valeurs[1:]):
                    if valeur == "-1":
                        statistiques.ajouter(f"{colonne}_non_renseignee_{annee}")

        statistiques.noter(f"{prefixe}_{annee}_lignes_conservees", lignes_conservees)


def ouvrir_fichiers_sortie(annees):
    fichiers = {}
    for nom_echantillon, _ in ECHANTILLONS:
        (DOSSIER_PROPRE / nom_echantillon).mkdir(parents=True, exist_ok=True)
        for prefixe in ("caract", "usagers"):
            for annee in annees:
                chemin = DOSSIER_PROPRE / nom_echantillon / f"{prefixe}-{annee}.csv"
                entete = "Num_Acc;lum;atm;agg" if prefixe == "caract" else "Num_Acc;grav"
                flux = open(chemin, "w", encoding="utf-8")
                flux.write(entete + "\n")
                fichiers[(nom_echantillon, prefixe, annee)] = flux
    return fichiers


def compter_lignes(chemin):
    with open(chemin, encoding="utf-8") as flux:
        return sum(1 for _ in flux) - 1


def main():
    annees = sorted(
        {int(nom.name.split("-")[-1].split(".")[0]) for nom in DOSSIER_BRUT.glob("*.csv")}
    )
    if not annees:
        sys.exit(f"Aucune donnee dans {DOSSIER_BRUT} - lancez d'abord 01_telecharger.sh")

    DOSSIER_RESULTATS.mkdir(parents=True, exist_ok=True)
    fichiers_sortie = ouvrir_fichiers_sortie(annees)
    statistiques = Statistiques()

    for annee in annees:
        for nature in ("caract", "usagers"):
            convertir_fichier_brut(annee, nature, fichiers_sortie, statistiques)
            print(f"  {nature} {annee} converti")

    for flux in fichiers_sortie.values():
        flux.close()

    lignes_statistiques = ["Preparation des donnees ONISR", ""]
    lignes_statistiques += [
        f"{nom}: {valeur}" for nom, valeur in sorted(statistiques.valeurs.items())
    ]
    (DOSSIER_RESULTATS / "preparation.txt").write_text(
        "\n".join(lignes_statistiques) + "\n", encoding="utf-8"
    )

    for annee in annees:
        accidents = compter_lignes(DOSSIER_PROPRE / "plein" / f"caract-{annee}.csv")
        usagers = compter_lignes(DOSSIER_PROPRE / "plein" / f"usagers-{annee}.csv")
        print(f"  {annee}: {accidents} accidents, {usagers} usagers")

    rejets = {
        nom: quantite
        for nom, quantite in statistiques.valeurs.items()
        if any(frag in nom for frag in ("_vide", "incomplete"))
    }
    if rejets:
        print("  Lignes rejetees (detail results/preparation.txt) :")
        for nom, quantite in sorted(rejets.items()):
            print(f"    {nom}: {quantite}")


if __name__ == "__main__":
    main()
