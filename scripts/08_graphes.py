#!/usr/bin/env python3
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "results" / "graphes"

LUMIERE = {
    "1": "Plein jour",
    "2": "Crépuscule / aube",
    "3": "Nuit sans éclairage",
    "4": "Nuit éclairage éteint",
    "5": "Nuit éclairage allumé",
}

METEO = {
    "1": "Normale",
    "2": "Pluie légère",
    "3": "Pluie forte",
    "4": "Neige / grêle",
    "5": "Brouillard / fumée",
    "6": "Vent fort",
    "7": "Temps eblouissant",
    "8": "Temps couvert",
    "9": "Autre",
    "-1": "Non renseigné",
}


def lire_resultat(chemin):
    with open(chemin, encoding="utf-8") as flux:
        return [
            {"cle": ligne[0], "connus": int(ligne[1]), "graves": int(ligne[2]), "taux": float(ligne[3])}
            for ligne in csv.reader(flux, delimiter="\t")
            if ligne
        ]


def configurer_axes(axe, titre, etiquette_y="Taux d'usagers graves (%)"):
    axe.set_title(titre, fontsize=12)
    axe.set_ylabel(etiquette_y)
    axe.grid(axis="y", linestyle=":", alpha=0.6)
    axe.set_axisbelow(True)


def tracer_lum_agg(resultats, chemin):
    couples = {}
    for ligne in resultats:
        lum, agg = ligne["cle"].split("-")
        couples.setdefault(lum, {})[agg] = ligne

    lumiers = sorted(couples)
    series = {"Hors agglomération": [], "En agglomération": []}
    for lum in lumiers:
        series["Hors agglomération"].append(couples[lum].get("1", {"taux": 0})["taux"])
        series["En agglomération"].append(couples[lum].get("2", {"taux": 0})["taux"])

    positions = range(len(lumiers))
    largeur = 0.38
    fig, axe = plt.subplots(figsize=(7.5, 4.2))
    for index, (nom, valeurs) in enumerate(series.items()):
        decalage = (index - 0.5) * largeur
        barres = axe.bar([p + decalage for p in positions], valeurs, largeur, label=nom)
        axe.bar_label(barres, fmt="%.1f", fontsize=8, padding=2)
    axe.set_xticks(list(positions))
    axe.set_xticklabels([LUMIERE[lum] for lum in lumiers], fontsize=9)
    axe.set_ylim(0, max(max(v) for v in series.values()) * 1.2)
    configurer_axes(axe, "Taux d'usagers graves selon la lumière et l'agglomération")
    axe.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)


def tracer_meteo(resultats, chemin):
    resultats = sorted(resultats, key=lambda ligne: int(ligne["cle"]))
    codes = [ligne["cle"] for ligne in resultats]
    taux = [ligne["taux"] for ligne in resultats]

    fig, axe = plt.subplots(figsize=(7.5, 4.2))
    barres = axe.bar(codes, taux, color="#4c78a8")
    axe.bar_label(barres, fmt="%.1f", fontsize=8, padding=2)
    axe.set_xticks(range(len(codes)))
    axe.set_xticklabels([METEO.get(code, code) for code in codes], fontsize=8, rotation=20, ha="right")
    axe.set_ylim(0, max(taux) * 1.2)
    configurer_axes(axe, "Taux d'usagers graves selon les conditions atmosphériques")
    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)


def main():
    dossier = Path(sys.argv[1]) if len(sys.argv) > 1 else RACINE / "results" / "hadoop" / "plein"
    SORTIE.mkdir(parents=True, exist_ok=True)

    lum_agg = lire_resultat(dossier / "job2_lum_agg.csv")
    meteo = lire_resultat(dossier / "job3_atm.csv")

    tracer_lum_agg(lum_agg, SORTIE / "taux_lum_agg.png")
    tracer_meteo(meteo, SORTIE / "taux_atm.png")

    for chemin in sorted(SORTIE.glob("*.png")):
        print(f"{chemin.relative_to(RACINE)} ({chemin.stat().st_size} octets)")


if __name__ == "__main__":
    main()
