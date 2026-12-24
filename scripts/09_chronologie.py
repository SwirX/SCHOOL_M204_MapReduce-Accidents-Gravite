#!/usr/bin/env python3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "results" / "graphes" / "chronologie.png"

ETAPE = [
    ("Google File System", "2003",
     "Stockage sur des machines\nordinaires, blocs répliqués"),
    ("MapReduce", "2004",
     "map, tri et reduce exécutés\nprès des données"),
    ("Hadoop : HDFS et YARN", "2005 à 2006",
     "Implémentation libre du\nmodèle, licence open source"),
    ("Notre mini-projet", "2026",
     "Cluster de 3 nœuds,\n3 jobs, données ONISR"),
]


def main():
    fig, axe = plt.subplots(figsize=(10.5, 4))
    axe.set_xlim(0, 10.5)
    axe.set_ylim(0, 4)
    axe.axis("off")

    largeur, hauteur = 2.2, 1.7
    positions = [0.3, 2.9, 5.5, 8.1]
    y_boite = 1.1
    couleurs = ["#e8eef7", "#e8eef7", "#dce9dd", "#f7e9d8"]

    for index, ((nom, annee, detail), x) in enumerate(zip(ETAPE, positions)):
        boite = FancyBboxPatch(
            (x, y_boite), largeur, hauteur,
            boxstyle="round,pad=0.06,rounding_size=0.12",
            linewidth=1.4, edgecolor="#33415c", facecolor=couleurs[index],
        )
        axe.add_patch(boite)
        axe.text(x + largeur / 2, y_boite + hauteur - 0.3, nom,
                 ha="center", va="center", fontsize=10.5, fontweight="bold")
        axe.text(x + largeur / 2, y_boite + hauteur - 0.68, annee,
                 ha="center", va="center", fontsize=9.5, color="#33415c")
        axe.text(x + largeur / 2, y_boite + 0.5, detail,
                 ha="center", va="center", fontsize=8.8)

        axe.text(x + largeur / 2, y_boite + hauteur + 0.42, f"Étape {index + 1}",
                 ha="center", va="center", fontsize=9, color="#6b7280")

        if index < len(ETAPE) - 1:
            fleche = FancyArrowPatch(
                (x + largeur + 0.08, y_boite + hauteur / 2),
                (positions[index + 1] - 0.08, y_boite + hauteur / 2),
                arrowstyle="-|>", mutation_scale=18,
                linewidth=1.8, color="#33415c",
            )
            axe.add_patch(fleche)

    axe.text(5.25, 0.45,
             "Même question à chaque étape : où placer les données et comment survivre à une panne ?",
             ha="center", va="center", fontsize=10, style="italic", color="#33415c")
    axe.text(5.25, 3.75, "Du GFS à notre cluster : placement des données et tolérance aux pannes",
             ha="center", va="center", fontsize=12.5, fontweight="bold")

    fig.tight_layout()
    fig.savefig(SORTIE, dpi=150, bbox_inches="tight")
    print(f"{SORTIE.relative_to(RACINE)} ({SORTIE.stat().st_size} octets)")


if __name__ == "__main__":
    main()
