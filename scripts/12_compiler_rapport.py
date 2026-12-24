#!/usr/bin/env python3
import html
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SOURCE = RACINE / "docs" / "rapport.md"
SORTIE_HTML = RACINE / "docs" / "rapport.html"
SORTIE_PDF = RACINE / "docs" / "Rapport_M204_Groupe3_Accidents.pdf"

CSS = """
@page { size: A4; margin: 18mm 16mm; }
* { box-sizing: border-box; }
body {
  font-family: "Carlito", "DejaVu Sans", sans-serif;
  font-size: 10.6pt; line-height: 1.5; color: #14202f;
  max-width: 100%; margin: 0;
}
h1 { font-size: 21pt; color: #123a63; margin: 0 0 4mm; line-height: 1.2; }
h2 { font-size: 14.5pt; color: #123a63; margin: 7mm 0 2.5mm;
     border-bottom: 1.6px solid #123a63; padding-bottom: 1.5mm; }
h3 { font-size: 11.6pt; color: #1d4f85; margin: 5mm 0 1.5mm; }
p { margin: 0 0 2.6mm; text-align: justify; }
ul, ol { margin: 0 0 3mm; padding-left: 6mm; }
li { margin-bottom: 1.2mm; }
strong { color: #0d2c4d; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 9.2pt;
       background: #eef2f7; padding: 0.4mm 1.2mm; border-radius: 2px; }
pre { background: #f5f7fa; border: 1px solid #d8e0ea; border-left: 3px solid #1d4f85;
      padding: 2.5mm 3mm; margin: 0 0 3.5mm; overflow-x: auto;
      page-break-inside: avoid; }
pre code { background: none; padding: 0; font-size: 8.6pt; line-height: 1.42; }
table { border-collapse: collapse; width: 100%; margin: 1mm 0 4mm;
        font-size: 9.4pt; page-break-inside: avoid; }
th { background: #123a63; color: #fff; text-align: left; padding: 1.8mm 2.2mm; }
td { border-bottom: 1px solid #d8e0ea; padding: 1.6mm 2.2mm; vertical-align: top; }
tr:nth-child(even) td { background: #f5f8fb; }
img { max-width: 100%; height: auto; display: block; margin: 2mm auto 4mm;
      page-break-inside: avoid; }
hr { border: none; border-top: 1px solid #c9d4e0; margin: 5mm 0; }
a { color: #1d4f85; }
p:first-of-type strong { font-size: 10pt; }
.couverture { border-bottom: 2.5px solid #123a63; padding-bottom: 4mm; margin-bottom: 5mm; }
"""


def verifier(texte, nom):
    if "—" in texte or "–" in texte:
        sys.exit(f"ERREUR : tiret cadratin ou en-dash interdit dans {nom}")
    for numero, ligne in enumerate(texte.splitlines(), 1):
        if ligne.strip() == "---":
            continue
        if re.search(r"\s+-\s+", ligne):
            sys.exit(f"ERREUR : tiret isolé en ponctuation dans {nom} ligne {numero} : {ligne}")


def bloc_code(corps):
    contenu = html.escape(corps.rstrip("\n"))
    return f"<pre><code>{contenu}</code></pre>"


def inline(texte):
    texte = html.escape(texte, quote=False)
    texte = re.sub(r"`([^`]+)`", r"<code>\1</code>", texte)
    texte = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", texte)
    texte = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", texte)
    texte = re.sub(
        r"!?\[([^\]]*)\]\(([^)]+)\)",
        lambda m: _lien(m),
        texte,
    )
    texte = re.sub(
        r"(?<![\(\"'])(https?://[^\s<)]+)",
        r'<a href="\1">\1</a>',
        texte,
    )
    return texte


def _lien(m):
    etiquette, cible = m.group(1), m.group(2)
    if m.group(0).startswith("!"):
        src = cible if cible.startswith(("http", "/")) else "../" + cible
        return f'<img src="{src}" alt="{html.escape(etiquette)}">'
    return f'<a href="{cible}">{html.escape(etiquette)}</a>'


def ligne_table(ligne):
    cellules = [c.strip() for c in ligne.strip().strip("|").split("|")]
    return cellules


def est_separateur(ligne):
    return bool(re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", ligne)) and "-" in ligne


def convertir(md):
    lignes = md.split("\n")
    sortie = []
    i = 0
    while i < len(lignes):
        ligne = lignes[i]

        if ligne.startswith("```"):
            bloc = []
            i += 1
            while i < len(lignes) and not lignes[i].startswith("```"):
                bloc.append(lignes[i])
                i += 1
            i += 1
            sortie.append(bloc_code("\n".join(bloc)))
            continue

        if ligne.startswith("# "):
            classe = ' class="couverture"' if not sortie else ""
            sortie.append(f"<h1{classe}>{inline(ligne[2:])}</h1>")
        elif ligne.startswith("## "):
            sortie.append(f"<h2>{inline(ligne[3:])}</h2>")
        elif ligne.startswith("### "):
            sortie.append(f"<h3>{inline(ligne[4:])}</h3>")
        elif ligne.strip() == "---":
            sortie.append("<hr>")
        elif ligne.startswith("> "):
            sortie.append(f"<blockquote>{inline(ligne[2:])}</blockquote>")
        elif re.match(r"^\s*\d+\.\s", ligne):
            items = []
            while i < len(lignes) and re.match(r"^\s*\d+\.\s", lignes[i]):
                items.append(f"<li>{inline(re.sub(r'^\\s*\\d+\\.\\s+', '', lignes[i]))}</li>")
                i += 1
            i -= 1
            sortie.append("<ol>" + "".join(items) + "</ol>")
        elif ligne.startswith("- "):
            items = []
            while i < len(lignes) and lignes[i].startswith("- "):
                items.append(f"<li>{inline(lignes[i][2:])}</li>")
                i += 1
            i -= 1
            sortie.append("<ul>" + "".join(items) + "</ul>")
        elif ligne.startswith("|") and i + 1 < len(lignes) and est_separateur(lignes[i + 1]):
            entetes = ligne_table(ligne)
            i += 2
            corps = []
            while i < len(lignes) and lignes[i].startswith("|"):
                corps.append(ligne_table(lignes[i]))
                i += 1
            i -= 1
            table = ["<table><thead><tr>"]
            table += [f"<th>{inline(c)}</th>" for c in entetes]
            table.append("</tr></thead><tbody>")
            for rangée in corps:
                table.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in rangée) + "</tr>")
            table.append("</tbody></table>")
            sortie.append("".join(table))
        elif ligne.strip() == "":
            pass
        else:
            paragraphe = [ligne]
            while (
                i + 1 < len(lignes)
                and lignes[i + 1].strip()
                and not lignes[i + 1].startswith(("#", "```", "|", "- ", "> "))
                and not re.match(r"^\s*\d+\.\s", lignes[i + 1])
                and lignes[i + 1].strip() != "---"
            ):
                i += 1
                paragraphe.append(lignes[i])
            sortie.append(f"<p>{inline(' '.join(paragraphe))}</p>")
        i += 1
    return "\n".join(sortie)


def main():
    md = SOURCE.read_text(encoding="utf-8")
    verifier(md, SOURCE.name)

    corps = convertir(md)
    document = (
        "<!DOCTYPE html><html lang=\"fr\"><head><meta charset=\"utf-8\">"
        "<title>Mini-projet MapReduce : gravité des accidents de la route</title>"
        f"<style>{CSS}</style></head><body>{corps}</body></html>"
    )
    SORTIE_HTML.write_text(document, encoding="utf-8")
    verifier(document, SORTIE_HTML.name)
    print(f"HTML : {SORTIE_HTML.relative_to(RACINE)}")

    resultat = subprocess.run(
        [
            "chromium", "--headless", "--no-sandbox", "--disable-gpu",
            "--disable-crash-reporter", "--disable-dev-shm-usage",
            "--allow-file-access-from-files",
            "--user-data-dir=/tmp/chromium_rapport_m204",
            "--no-pdf-header-footer",
            f"--print-to-pdf={SORTIE_PDF}",
            f"file://{SORTIE_HTML}",
        ],
        capture_output=True, text=True, timeout=180,
    )
    if resultat.returncode != 0:
        sys.exit(f"ERREUR chromium : {resultat.stderr[-800:]}")
    print(f"PDF  : {SORTIE_PDF.relative_to(RACINE)} ({SORTIE_PDF.stat().st_size} octets)")


if __name__ == "__main__":
    main()
