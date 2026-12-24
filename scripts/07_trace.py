#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
PROJET = RACINE / "projets" / "accidents"
SORTIE = RACINE / "results" / "trace.md"
NOMBRE_ACCIDENTS = 4


def executer(script, entree):
    resultat = subprocess.run(
        [sys.executable, str(PROJET / script)],
        input=entree,
        capture_output=True,
        text=True,
        check=True,
    )
    return resultat.stdout


def trier(paires):
    resultat = subprocess.run(
        ["sort"],
        input=paires,
        capture_output=True,
        text=True,
        check=True,
        env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
    )
    return resultat.stdout


def selectionner_accidents(dossier, nombre):
    fichier_caract = sorted(dossier.glob("caract-*.csv"))[0]
    with open(fichier_caract, encoding="utf-8") as flux:
        toutes_lignes = flux.readlines()
    entree = [toutes_lignes[0]] + [
        ligne for ligne in toutes_lignes[1:] if not ligne.startswith("Num_Acc;")
    ][:nombre]
    numeros = {ligne.split(";")[0] for ligne in entree[1:]}

    for chemin in sorted(dossier.glob("usagers-*.csv")):
        with open(chemin, encoding="utf-8") as flux:
            lignes = flux.readlines()
        retenues = [lignes[0]] + [
            ligne for ligne in lignes[1:]
            if not ligne.startswith("Num_Acc;") and ligne.split(";")[0] in numeros
        ]
        if len(retenues) > 1:
            entree += retenues
    return entree


def section(titre, corps, detail=None):
    if isinstance(corps, list):
        corps = "".join(corps)
    lignes = [f"### {titre}", "", "```"]
    lignes += corps.rstrip("\n").split("\n")
    lignes.append("```")
    if detail:
        lignes += ["", detail]
    lignes.append("")
    return lignes


def construire_trace(dossier):
    entree = selectionner_accidents(dossier, NOMBRE_ACCIDENTS)
    lignes = [
        "# Trace d'une exécution à la main",
        "",
        f"Entrée : {NOMBRE_ACCIDENTS} accidents (fichier caractéristiques) et leurs usagers, "
        f"extraits de `{dossier.relative_to(RACINE)}`.",
        "",
    ]

    lignes += section("Étape 1 — Découpage (splits)", entree,
                      "Les fichiers sont découpés en blocs ; chaque mapper lit un bloc entier. "
                      "Les lignes d'en-tête sont sautées par le mapper.")

    paires_job1 = executer("job1_jointure/mapper.py", "".join(entree))
    lignes += section("Étape 2 — Map (job 1)", paires_job1,
                      "Chaque ligne devient une paire (clé = Num_Acc, valeur = origine + champs). "
                      "Le mapper ne joint encore rien.")

    paires_triees = trier(paires_job1)
    lignes += section("Étape 3 — Shuffle & sort", paires_triees,
                      "Hadoop trie toutes les paires par clé : les éléments d'un même accident "
                      "se retrouvent contigus, prêts pour le reducer.")

    jointes = executer("job1_jointure/reducer.py", paires_triees)
    lignes += section("Étape 4 — Reduce (job 1) : la jointure", jointes,
                      "Le reducer accumule la ligne caractéristiques et les lignes usagers du "
                      "groupe, puis écrit une ligne jointe par usager.")

    paires_job2 = executer("job2_lum_agg/mapper.py", jointes)
    lignes += section("Étape 5 — Map (job 2)", paires_job2,
                      "Clé = couple (lum, agg) ; valeur = (1 si gravement touché, 1 usager de "
                      "gravité connue).")

    combines = executer("job2_lum_agg/combiner.py", trier(paires_job2))
    lignes += section("Étape 6 — Combiner (job 2)", combines,
                      "Le combiner regroupe déjà sur l'ouvrier : moins de paires traversent le "
                      "réseau. La somme de sommes partielles reste exacte.")

    reduites = executer("job2_lum_agg/reducer.py", trier(combines))
    lignes += section("Étape 7 — Reduce (job 2) : les taux", reduites,
                      "Le reducer final additionne les totaux et calcule le taux en pourcentage "
                      "(`graves / connus × 100`).")

    return "\n".join(lignes) + "\n"


def main():
    dossier = Path(sys.argv[1]) if len(sys.argv) > 1 else RACINE / "data" / "propres" / "10pct"
    SORTIE.write_text(construire_trace(dossier), encoding="utf-8")
    print(f"trace écrite dans {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
