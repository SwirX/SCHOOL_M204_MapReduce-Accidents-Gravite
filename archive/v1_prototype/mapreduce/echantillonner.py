#!/usr/bin/env python3
import glob
import os
import sys
import zlib


def main():
    source, sortie, pour_mille = sys.argv[1], sys.argv[2], int(sys.argv[3])
    os.makedirs(sortie, exist_ok=True)
    for chemin in sorted(glob.glob(os.path.join(source, "*.csv"))):
        with open(chemin, "rb") as f, open(os.path.join(sortie, os.path.basename(chemin)), "wb") as g:
            g.write(f.readline())
            for ligne in f:
                num_acc = ligne.split(b";", 1)[0].strip(b'"')
                if zlib.crc32(num_acc) % 1000 < pour_mille:
                    g.write(ligne)


if __name__ == "__main__":
    main()
