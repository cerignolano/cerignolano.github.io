"""Pagina HTML di revisione della sezione italiano → dialetto e dei riquadri tematici:
a sinistra la pagina del PDF, a destra voci e riquadri di quella pagina come li ha capiti
l'analisi.

Uso:
    .venv/Scripts/python estrazione/campione_italiano.py [pagine...]  (predefinite: 262 275 334)

Scrive `estrazione/output/campione_italiano.html`.
"""

from __future__ import annotations

import base64
import html
import json
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))

from campione_voci import rendi  # noqa: E402

RADICE = Path(__file__).resolve().parent.parent
PDF = RADICE / "Dizionario-dialettale-cerignolano-2010.pdf"
OUT = RADICE / "estrazione" / "output"


def parola(el: dict) -> str:
    """Una traduzione: verde se collegata a una voce dialettale, grigia se no."""
    classe = "trovata" if el["id_voci"] else "mancante"
    titolo = ("→ " + ", ".join(el["id_voci"])) if el["id_voci"] else "nessuna voce corrispondente"
    s = f'<span class="{classe}" title="{html.escape(titolo)}">{rendi(el["grafia"])}</span>'
    if el["nota"]:
        s += f' <span class="nota">({rendi(el["nota"])})</span>'
    return s


def scheda_voce(v: dict) -> str:
    testa = f'<b>{html.escape(v["lemma"])}</b>'
    if v["nota"]:
        testa += f' <span class="nota">({rendi(v["nota"])})</span>'
    corpo = ", ".join(parola(t) for t in v["traduzioni"])
    if v["rimandi"]:
        corpo += " ".join(f'<span class="nota">vedi</span> <b>{html.escape(r["voce"])}</b>'
                          for r in v["rimandi"])
    frasi = "".join(f'<div class="frase">{html.escape(f["italiano"] or "")}: '
                    f'{rendi(f["dialetto"])}</div>' for f in v["fraseologia"])
    dubbi = (f'<div class="dubbi">⚠ {html.escape("; ".join(v["dubbi"]))}</div>'
             if v["dubbi"] else "")
    return f'<div class="voce">{testa} — {corpo}{frasi}{dubbi}</div>'


def scheda_tema(t: dict) -> str:
    gruppi = []
    for g in t["gruppi"]:
        titolo = f'<span class="sc">{html.escape(g["titolo"])}:</span> ' if g["titolo"] else ""
        gruppi.append(f'<p>{titolo}{", ".join(parola(p) for p in g["parole"])}</p>')
    return (f'<div class="tema"><div class="titolo">{html.escape(t["titolo"])}</div>'
            f'{"".join(gruppi)}</div>')


def main() -> int:
    pagine = [int(x) for x in sys.argv[1:]] or [262, 275, 334]
    voci = json.loads((OUT / "voci_italiano.json").read_text(encoding="utf-8"))
    temi = json.loads((OUT / "temi.json").read_text(encoding="utf-8"))
    doc = pymupdf.open(PDF)
    sezioni = []
    for n in pagine:
        img = base64.b64encode(doc[n - 1].get_pixmap(dpi=110).tobytes("png")).decode()
        contenuto = "".join(scheda_tema(t) for t in temi if t["pagina"] == n)
        contenuto += "".join(scheda_voce(v) for v in voci if v["pagina"] == n)
        sezioni.append(f'<section><h2>Pagina {n}</h2><div class="coppia">'
                       f'<img src="data:image/png;base64,{img}" alt="Pagina {n} del PDF">'
                       f'<div>{contenuto}</div></div></section>')
    pagina = f"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8">
<title>Campione italiano → dialetto — Dizionario cerignolano</title>
<style>
body {{ font-family: Georgia, serif; margin: 1.5rem; background: #faf8f4; color: #222; }}
h1 {{ font-size: 1.4rem; }} h2 {{ font-size: 1.1rem; border-bottom: 1px solid #ccc; }}
.coppia {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }}
.coppia img {{ width: 100%; border: 1px solid #ccc; background: white; position: sticky; top: .5rem; }}
.voce {{ padding: .2rem .4rem; border-bottom: 1px solid #ebe6dc; font-size: .93rem; }}
.tema {{ background: #e4e8ec; border-radius: 6px; padding: .5rem .8rem; margin-bottom: .8rem; font-size: .9rem; }}
.tema .titolo {{ font-variant: small-caps; font-weight: bold; text-align: center; font-size: 1.05rem; }}
.tema p {{ margin: .35rem 0; }}
.sc {{ font-variant: small-caps; font-weight: bold; }}
.trovata {{ font-style: italic; color: #1d6b2f; border-bottom: 1px dotted #1d6b2f; }}
.mancante {{ font-style: italic; color: #777; }}
.nota {{ color: #666; font-size: .9em; }}
.frase {{ margin-left: 1rem; font-size: .9em; }}
.emuta {{ font-size: .72em; color: #b04a1a; }}
.dubbi {{ color: #a33; font-size: .85em; }}
@media (max-width: 800px) {{ .coppia {{ grid-template-columns: 1fr; }} .coppia img {{ position: static; }} }}
</style></head><body>
<h1>Campione italiano → dialetto e riquadri tematici</h1>
<p>Le parole dialettali in <span class="trovata">verde</span> sono collegate a una voce del
dizionario dialetto → italiano (nel sito saranno link); quelle in
<span class="mancante">grigio</span> non hanno una voce corrispondente. Passa il mouse su
una parola per vedere a quale voce è collegata.</p>
{''.join(sezioni)}
</body></html>"""
    destinazione = OUT / "campione_italiano.html"
    destinazione.write_text(pagina, encoding="utf-8")
    print(destinazione)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
