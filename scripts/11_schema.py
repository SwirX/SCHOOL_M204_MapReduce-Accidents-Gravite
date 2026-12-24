#!/usr/bin/env python3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "results" / "graphes" / "schema_pipeline.png"

ETAPES = [
    ("split", "blocs de 128 Mo\nlus par chaque mapper", "#e8eef7"),
    ("map", "1 ligne -> 1 paire\n(clé, valeur)", "#e8eef7"),
    ("combine", "sommes partielles\nsur l'ouvrier", "#dce9dd"),
    ("partition", "hash(clé) % nb_reducers", "#f7e9d8"),
    ("shuffle & sort", "tri par clé\nsur le réseau", "#f7e9d8"),
    ("reduce", "un groupe de clés\n-> 1 résultat", "#e8eef7"),
    ("sortie", "part-00000\ndans HDFS", "#e8eef7"),
]


def main():
    fig, axe = plt.subplots(figsize=(13.5, 5.0))
    axe.set_xlim(0, 13.9)
    axe.set_ylim(0.2, 5.1)
    axe.axis("off")

    largeur, hauteur = 1.62, 1.5
    ecart = 1.94
    x0 = 0.35
    y_boite = 2.55

    for index, (nom, detail, couleur) in enumerate(ETAPES):
        x = x0 + index * ecart
        boite = FancyBboxPatch(
            (x, y_boite), largeur, hauteur,
            boxstyle="round,pad=0.05,rounding_size=0.1",
            linewidth=1.3, edgecolor="#33415c", facecolor=couleur,
        )
        axe.add_patch(boite)
        axe.text(x + largeur / 2, y_boite + hauteur - 0.32, nom,
                 ha="center", va="center", fontsize=11, fontweight="bold")
        axe.text(x + largeur / 2, y_boite + 0.55, detail,
                 ha="center", va="center", fontsize=8.2)

        if index < len(ETAPES) - 1:
            axe.add_patch(FancyArrowPatch(
                (x + largeur + 0.04, y_boite + hauteur / 2),
                (x + ecart - 0.04, y_boite + hauteur / 2),
                arrowstyle="-|>", mutation_scale=15, linewidth=1.5, color="#33415c",
            ))

    axe.annotate("", xy=(x0 + 6 * ecart + largeur / 2, y_boite - 0.35),
                 xytext=(x0 + largeur / 2, y_boite - 0.35),
                 arrowprops=dict(arrowstyle="-|>", linewidth=1.4,
                                 color="#b45309", linestyle="--"))
    axe.text((x0 * 2 + 6 * ecart + largeur) / 2, y_boite - 0.62,
             "les paires voyagent sur le réseau : c'est le coût de MapReduce",
             ha="center", va="center", fontsize=9.5, color="#b45309", style="italic")

    axe.text(6.75, 4.75,
             "D'un fichier CSV aux taux : les 7 étapes d'un job Hadoop Streaming",
             ha="center", va="center", fontsize=13, fontweight="bold")

    axe.text(6.75, 1.55,
             "job 1 : split, map, shuffle & sort, reduce. Pas de combiner : il faut transmettre toutes les lignes d'un même accident.",
             ha="center", va="center", fontsize=9.5, color="#33415c")
    axe.text(6.75, 1.15,
             "jobs 2 et 3 : split, map, combine, partition, shuffle & sort, reduce",
             ha="center", va="center", fontsize=9.5, color="#33415c")
    axe.text(6.75, 0.6,
             "chaque étape précédente est écrite sur disque puis relue : c'est la limite étudiée en partie 3",
             ha="center", va="center", fontsize=9.5, color="#b45309")

    fig.tight_layout()
    fig.savefig(SORTIE, dpi=150, bbox_inches="tight")
    print(f"{SORTIE.relative_to(RACINE)} ({SORTIE.stat().st_size} octets)")


if __name__ == "__main__":
    main()
