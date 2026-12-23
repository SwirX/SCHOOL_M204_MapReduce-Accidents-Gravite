import sys

cle_en_cours = None
graves = 0
usagers_connus = 0

for ligne_brute in sys.stdin:
    cle, ligne_graves, ligne_connus = ligne_brute.rstrip("\r\n").split("\t")
    if cle != cle_en_cours:
        if cle_en_cours is not None:
            print(f"{cle_en_cours}\t{graves}\t{usagers_connus}")
        cle_en_cours, graves, usagers_connus = cle, 0, 0
    graves += int(ligne_graves)
    usagers_connus += int(ligne_connus)

if cle_en_cours is not None:
    print(f"{cle_en_cours}\t{graves}\t{usagers_connus}")
