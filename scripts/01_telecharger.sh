#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

URL_API_JEU="https://www.data.gouv.fr/api/1/datasets/53698f4ca3a729239d2036df/"
DOSSIER_BRUT="data/brut"
ANNEES=("$@")
[ ${#ANNEES[@]} -eq 0 ] && ANNEES=(2019 2020 2021)

mkdir -p "$DOSSIER_BRUT"
REQUETE_API="$DOSSIER_BRUT/.api.json"

echo "== Interrogation de l'API data.gouv.fr"
curl -fsSL --retry 3 "$URL_API_JEU" -o "$REQUETE_API"

for annee in "${ANNEES[@]}"; do
  for nature in caract usagers; do
    url="$(python3 - "$REQUETE_API" "$nature" "$annee" <<'PY'
import json
import re
import sys

_, chemin_api, nature, annee = sys.argv
titres_officiels = {
    "usagers": rf"^usagers-{annee}\.csv$",
    "caract": rf"^car\w*istiques-{annee}\.csv$",
}
jeu = json.load(open(chemin_api, encoding="utf-8"))
for ressource in jeu.get("resources", []):
    if re.match(titres_officiels[nature], ressource.get("title", ""), re.IGNORECASE):
        print(ressource["url"])
        break
PY
)"
    if [ -z "$url" ]; then
      echo "!! Aucune ressource $nature $annee dans le jeu de données" >&2
      continue
    fi
    fichier="$DOSSIER_BRUT/$(basename "$url")"
    if [ -s "$fichier" ]; then
      echo "  $(basename "$fichier") déjà présent"
      continue
    fi
    echo "== Téléchargement $nature $annee"
    curl -fsSL --retry 3 -o "$fichier" "$url"
  done
done

rm -f "$REQUETE_API"
echo "== Fichiers dans $DOSSIER_BRUT :"
ls -lh "$DOSSIER_BRUT" | awk 'NR>1 {printf "  %-40s %s\n", $9, $5}'
