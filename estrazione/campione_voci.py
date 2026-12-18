"""Pagina HTML di revisione delle voci scomposte: a sinistra la pagina del PDF, a destra le
voci di quella pagina con i campi riconosciuti (categoria, etimologia, significati, …).

Uso:
    .venv/Scripts/python estrazione/campione_voci.py [pagine...]   (predefinite: 16 96 128 216)

Scrive `estrazione/output/campione_voci.html`.
"""

from __future__ import annotations

import base64
import html
import json
import re
import sys
from pathlib import Path

import pymupdf

RADICE = Path(__file__).resolve().parent.parent
PDF = RADICE / "Dizionario-dialettale-cerignolano-2010.pdf"
VOCI = RADICE / "estrazione" / "output" / "voci_dialetto.json"
USCITA = RADICE / "estrazione" / "output" / "campione_voci.html"

NOMI_RIMANDI = {
    "vedi": "vedi", "femminile": "femminile di", "plurale": "plurale di",
    "variante": "variante", "forma_moderna": "forma moderna", "forma_arcaica": "forma arcaica",
    "forma_di": "forma di",
}


def rendi(s: str | None) -> str:
    """Converte il markup dei dati (_corsivo_, {e}, ^n) in HTML."""
    if not s:
        return ""
    s = html.escape(s)
    s = re.sub(r"_(.+?)_", r"<i>\1</i>", s)
    s = s.replace("{e}", '<span class="emuta">e</span>')
    s = re.sub(r"\^(\d+)", r"<sup>\1</sup>", s)
    return s


def scheda(v: dict) -> str:
    righe = []
    lemma = rendi(v["grafia"])
    if v["omografo"]:
        lemma += f"<sup>{v['omografo']}</sup>"
    testa = f'<div class="lemma">{lemma}'
    if v["categoria"]:
        testa += f' <span class="cat">{html.escape(v["categoria"])}</span>'
    testa += f' <span class="id">{html.escape(v["id"])}</span></div>'
    righe.append(testa)
    if v["etimologia"]:
        da = v["etimologia"]["da_voci"]
        extra = f' <span class="nota">→ voci: {", ".join(map(html.escape, da))}</span>' if da else ""
        righe.append(f'<div class="campo"><span class="et">etimologia</span> '
                     f'{rendi(v["etimologia"]["testo"])}{extra}</div>')
    if v["significati"]:
        lista = "".join(f"<li>{rendi(s)}</li>" for s in v["significati"])
        righe.append(f'<div class="campo"><span class="et">significati</span><ol>{lista}</ol></div>')
    if v["fraseologia"]:
        lista = []
        for f in v["fraseologia"]:
            ita = f" — {rendi(f['italiano'])}" if f["italiano"] else ""
            lista.append(f'<li><span class="tipo">{f["tipo"]}</span> {rendi(f["dialetto"])}{ita}</li>')
        righe.append(f'<div class="campo"><span class="et">fraseologia</span><ul>{"".join(lista)}</ul></div>')
    if v["rimandi"]:
        lista = ", ".join(f'{NOMI_RIMANDI.get(r["tipo"], r["tipo"])} <i>{rendi(r["grafia"])}</i>'
                          for r in v["rimandi"])
        righe.append(f'<div class="campo"><span class="et">rimandi</span> {lista}</div>')
    if v["dubbi"] or v.get("rimandi_non_trovati"):
        d = list(v["dubbi"])
        if v.get("rimandi_non_trovati"):
            d.append("rimando a lemma non trovato: " + ", ".join(v["rimandi_non_trovati"]))
        righe.append(f'<div class="dubbi">⚠ {html.escape("; ".join(d))}</div>')
    return f'<article>{"".join(righe)}</article>'


def main() -> int:
    pagine = [int(x) for x in sys.argv[1:]] or [16, 96, 128, 216]
    voci = json.loads(VOCI.read_text(encoding="utf-8"))
    doc = pymupdf.open(PDF)
    sezioni = []
    for n in pagine:
        img = base64.b64encode(doc[n - 1].get_pixmap(dpi=110).tobytes("png")).decode()
        schede = "\n".join(scheda(v) for v in voci if v["pagina"] == n)
        sezioni.append(f"""
<section><h2>Pagina {n}</h2>
<div class="coppia"><img src="data:image/png;base64,{img}" alt="Pagina {n} del PDF">
<div>{schede}</div></div></section>""")
    pagina = f"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8">
<title>Campione voci scomposte — Dizionario cerignolano</title>
<style>
body {{ font-family: Georgia, serif; margin: 1.5rem; background: #faf8f4; color: #222; }}
h1 {{ font-size: 1.4rem; }} h2 {{ font-size: 1.1rem; border-bottom: 1px solid #ccc; }}
.coppia {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }}
.coppia img {{ width: 100%; border: 1px solid #ccc; background: white; position: sticky; top: 0.5rem; }}
article {{ background: white; border: 1px solid #e2ddd3; border-radius: 6px; padding: .5rem .8rem; margin-bottom: .6rem; font-size: .93rem; }}
.lemma {{ font-weight: bold; font-size: 1.08rem; }}
.cat {{ font-weight: normal; font-style: italic; color: #555; }}
.id {{ font-weight: normal; font-family: monospace; font-size: .75rem; color: #999; float: right; }}
.campo {{ margin-top: .25rem; }}
.et {{ font-family: sans-serif; font-size: .68rem; text-transform: uppercase; letter-spacing: .04em; color: #8a6d3b; margin-right: .3rem; }}
.tipo {{ font-family: sans-serif; font-size: .68rem; background: #efe7d6; border-radius: 3px; padding: 0 .3rem; color: #6b5427; }}
ol, ul {{ margin: .15rem 0 .15rem 1.2rem; padding: 0; }}
.emuta {{ font-size: .72em; color: #b04a1a; }}
.nota {{ color: #777; font-size: .85em; }}
.dubbi {{ margin-top: .3rem; color: #a33; font-size: .85em; }}
@media (max-width: 800px) {{ .coppia {{ grid-template-columns: 1fr; }} .coppia img {{ position: static; }} }}
</style></head><body>
<h1>Campione delle voci scomposte (dialetto → italiano)</h1>
<p>A destra ogni voce è divisa nei campi riconosciuti automaticamente. Le <span class="emuta">e</span>
in rosso sono le «e» mute; il codice grigio in alto a destra è l'identificativo della voce
(sarà l'indirizzo della sua pagina nel sito).</p>
{''.join(sezioni)}
</body></html>"""
    USCITA.write_text(pagina, encoding="utf-8")
    print(USCITA)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
