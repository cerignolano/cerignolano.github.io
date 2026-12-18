"""Pagina HTML di revisione dei testi del passo 6: premessa, avvertenze, abbreviazioni
(del libro e aggiunte), bibliografia, poesia con traduzione a fronte, crediti, illustrazioni.

Uso:
    .venv/Scripts/python estrazione/campione_testi.py

Scrive `estrazione/output/campione_testi.html` (le immagini sono incluse nella pagina).
"""

from __future__ import annotations

import base64
import html
import json
import re
from pathlib import Path

import markdown

RADICE = Path(__file__).resolve().parent.parent
OUT = RADICE / "estrazione" / "output"
TESTI = OUT / "testi"
IMMAGINI = OUT / "immagini"


def md(testo: str) -> str:
    h = markdown.markdown(testo)
    return h.replace("{e}", '<span class="emuta">e</span>')


def in_linea(s: str | None) -> str:
    if not s:
        return ""
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"_(.+?)_", r"<i>\1</i>", s)
    return s.replace("{e}", '<span class="emuta">e</span>')


def main() -> int:
    parti = []
    indice = []

    def sezione(ident: str, titolo: str, corpo: str):
        indice.append(f'<a href="#{ident}">{titolo}</a>')
        parti.append(f'<section id="{ident}">{corpo}</section>')

    sezione("premessa", "Premessa", md((TESTI / "premessa.md").read_text(encoding="utf-8")))
    sezione("avvertenze", "Avvertenze", md((TESTI / "avvertenze.md").read_text(encoding="utf-8")))

    libro = json.loads((TESTI / "abbreviazioni.json").read_text(encoding="utf-8"))
    aggiunte = json.loads((RADICE / "estrazione" / "abbreviazioni_aggiuntive.json")
                          .read_text(encoding="utf-8"))["abbreviazioni"]
    righe = [f"<tr><td><i>{html.escape(a['sigla'])}</i></td><td>{html.escape(a['significato'])}"
             f"</td><td></td></tr>" for a in libro]
    righe += [f'<tr class="aggiunta"><td><i>{html.escape(a["sigla"])}</i></td>'
              f'<td>{in_linea(a["significato"])}</td><td>aggiunta{" — da verificare" if a["da_verificare"] else ""}'
              f' ({a["voci"]} voci)</td></tr>' for a in aggiunte]
    sezione("abbreviazioni", "Abbreviazioni",
            f"<h1>Abbreviazioni</h1><p>{len(libro)} dal libro (p. 10); in giallo le "
            f"{len(aggiunte)} usate nelle voci ma <b>assenti dalla tabella del libro</b>, con "
            f"una spiegazione proposta da confermare.</p>"
            f'<table><tr><th>Sigla</th><th>Significato</th><th>Fonte</th></tr>{"".join(righe)}</table>')

    sezione("bibliografia", "Bibliografia",
            md((TESTI / "bibliografia.md").read_text(encoding="utf-8")))

    p = json.loads((TESTI / "poesia.json").read_text(encoding="utf-8"))
    versi = "".join(f"<tr><td><i>{in_linea(v['dialetto'])}</i></td><td>{in_linea(v['italiano'])}"
                    f"</td></tr>" for v in p["versi"])
    sezione("poesia", "Poesia",
            f"<h1><i>{in_linea(p['titolo_dialetto'])}</i></h1>"
            f"<p><b>{html.escape(p['titolo_italiano'])}</b> — di {html.escape(p['autore'])}, "
            f"traduzione di {html.escape(p['traduttore'] or '?')}</p>"
            f'<table class="poesia">{versi}</table>')

    sezione("crediti", "Crediti", md((TESTI / "crediti.md").read_text(encoding="utf-8")))

    imm = json.loads((TESTI / "immagini.json").read_text(encoding="utf-8"))
    figure = []
    for i in imm:
        dati = base64.b64encode((IMMAGINI / i["file"]).read_bytes()).decode()
        titolo = f"<b><i>{html.escape(i['titolo'])}</i></b><br>" if i["titolo"] else ""
        voci = f"<br><small>voci collegate: {', '.join(i['voci'])}</small>" if i["voci"] else ""
        figure.append(f'<figure><img src="data:image/png;base64,{dati}" '
                      f'alt="{html.escape(i["descrizione"])}"><figcaption>{titolo}'
                      f'{html.escape(i["descrizione"])} <small>(p. {i["pagina"]})</small>'
                      f'{voci}</figcaption></figure>')
    sezione("immagini", "Illustrazioni",
            "<h1>Illustrazioni</h1><p>Le descrizioni sono una mia proposta (servono a chi "
            f"non vede l'immagine): correggile pure.</p><div class=\"galleria\">{''.join(figure)}</div>")

    pagina = f"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8">
<title>Campione testi — Dizionario cerignolano</title>
<style>
body {{ font-family: Georgia, serif; margin: 0 auto; max-width: 52rem; padding: 1.5rem; background: #faf8f4; color: #222; line-height: 1.5; }}
nav {{ position: sticky; top: 0; background: #faf8f4; padding: .5rem 0; border-bottom: 1px solid #ccc; }}
nav a {{ margin-right: 1rem; color: #8a4b12; }}
section {{ margin: 2rem 0; padding-bottom: 1rem; border-bottom: 1px solid #ddd; }}
h1 {{ font-size: 1.5rem; }} h2 {{ font-size: 1.15rem; }}
table {{ border-collapse: collapse; width: 100%; font-size: .93rem; }}
td, th {{ padding: .15rem .5rem; border-bottom: 1px solid #ebe6dc; text-align: left; vertical-align: top; }}
tr.aggiunta {{ background: #fff3c4; }}
table.poesia td {{ width: 50%; border: none; padding: .05rem .5rem; }}
.sc {{ font-variant: small-caps; }}
.emuta {{ font-size: .72em; color: #b04a1a; }}
.galleria {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr)); gap: 1rem; }}
figure {{ margin: 0; background: white; border: 1px solid #ddd; padding: .5rem; font-size: .85rem; }}
figure img {{ width: 100%; }}
</style></head><body>
<nav>{''.join(indice)}</nav>
{''.join(parti)}
</body></html>"""
    destinazione = OUT / "campione_testi.html"
    destinazione.write_text(pagina, encoding="utf-8")
    print(destinazione)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
