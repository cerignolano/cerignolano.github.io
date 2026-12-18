"""Crea una pagina HTML di confronto: a sinistra la pagina del PDF, a destra il testo estratto.

Uso:
    .venv/Scripts/python estrazione/campione.py [pagine...]      (predefinite: 16 128 262)

Scrive `estrazione/output/campione.html`.
"""

from __future__ import annotations

import base64
import html
import json
import sys
from pathlib import Path

import pymupdf

RADICE = Path(__file__).resolve().parent.parent
PDF = RADICE / "Dizionario-dialettale-cerignolano-2010.pdf"
USCITA = RADICE / "estrazione" / "output"


def carica_righe() -> dict[int, list[dict]]:
    per_pagina: dict[int, list[dict]] = {}
    for f in sorted(USCITA.glob("*.jsonl")):
        for riga in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(riga)
            per_pagina.setdefault(r["pagina"], []).append(r)
    return per_pagina


def riga_html(r: dict) -> str:
    out = []
    for p in r["pezzi"]:
        t = html.escape(p["testo"])
        if p["tipo"] == "e_muta":
            t = f'<span class="emuta">{t}</span>'
        elif p["tipo"] == "apice":
            t = f"<sup>{t}</sup>"
        stile = p["stile"]
        if stile in ("b", "bi"):
            t = f"<b>{t}</b>"
        if stile in ("i", "bi"):
            t = f"<i>{t}</i>"
        if stile == "sc":
            t = f'<span class="sc">{t}</span>'
        out.append(t)
    classe = "riquadro" if r["colonna"] == "riquadro" else ""
    return f'<div class="riga {classe}">{"".join(out)}</div>'


def main() -> int:
    pagine = [int(x) for x in sys.argv[1:]] or [16, 128, 262]
    doc = pymupdf.open(PDF)
    righe = carica_righe()
    sezioni = []
    for n in pagine:
        png = doc[n - 1].get_pixmap(dpi=110).tobytes("png")
        img = base64.b64encode(png).decode()
        # le righe della pagina: riquadri prima (in genere sono in alto), poi colonne
        elenco = sorted(righe.get(n, []), key=lambda r: r["colonna"] != "riquadro")
        testo = "\n".join(riga_html(r) for r in elenco)
        sezioni.append(f"""
<section>
  <h2>Pagina {n}</h2>
  <div class="coppia">
    <img src="data:image/png;base64,{img}" alt="Pagina {n} del PDF">
    <div class="testo">{testo}</div>
  </div>
</section>""")
    pagina = f"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8">
<title>Campione estrazione — Dizionario cerignolano</title>
<style>
body {{ font-family: Georgia, serif; margin: 1.5rem; background: #faf8f4; color: #222; }}
h1 {{ font-size: 1.4rem; }} h2 {{ font-size: 1.1rem; border-bottom: 1px solid #ccc; }}
.legenda > span {{ margin-right: 1.2rem; }}
.coppia {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }}
.coppia img {{ width: 100%; border: 1px solid #ccc; background: white; }}
.testo {{ font-size: 0.95rem; line-height: 1.45; }}
.riga {{ padding: 1px 4px; }}
.riga:nth-child(odd) {{ background: #f0ece4; }}
.riquadro {{ background: #dfe3e8 !important; }}
.emuta {{ font-size: 0.72em; color: #b04a1a; }}
.sc {{ font-variant: small-caps; font-weight: bold; }}
sup {{ color: #1a5fb0; }}
@media (max-width: 800px) {{ .coppia {{ grid-template-columns: 1fr; }} }}
</style></head><body>
<h1>Campione dell'estrazione grezza</h1>
<p class="legenda"><span><b>grassetto</b> = lemma</span><span><i>corsivo</i></span>
<span>abb<span class="emuta">e</span>nge = «e» muta (in rosso)</span>
<span>magghie<sup>2</sup> = omografo</span>
<span style="background:#dfe3e8">riquadro tematico</span></p>
<p>Ogni riga del testo estratto corrisponde a una riga del libro; le parole spezzate a fine riga
sono già ricomposte, e le intestazioni in cima alla pagina sono state tolte.</p>
{''.join(sezioni)}
</body></html>"""
    destinazione = USCITA / "campione.html"
    destinazione.write_text(pagina, encoding="utf-8")
    print(destinazione)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
