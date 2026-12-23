import sys

cle_en_cours = None
graves = 0
usagers_connus = 0


def afficher_taux():
    taux_pourcent = 100 * graves / usagers_connus if usagers_connus else 0.0
    print(f"{cle_en_cours}\t{usagers_connus}\t{graves}\t{taux_pourcent:.2f}")


for ligne_brute in sys.stdin:
    cle, ligne_graves, ligne_connus = ligne_brute.rstrip("\r\n").split("\t")
    if cle != cle_en_cours:
        if cle_en_cours is not None:
            afficher_taux()
        cle_en_cours, graves, usagers_connus = cle, 0, 0
    graves += int(ligne_graves)
    usagers_connus += int(ligne_connus)

if cle_en_cours is not None:
    afficher_taux()
