"""Genera il sito statico in `pubblico/` a partire dai dati in `dati/`.

Uso:
    .venv/Scripts/python sito/genera.py

Per vederlo sul computer, dopo averlo generato:
    .venv/Scripts/python sito/anteprima.py        (poi aprire http://localhost:8000)

La cartella `pubblico/` si cancella e si rifà ogni volta: non modificarla a mano.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote

import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent
PUBBLICO = RADICE / "pubblico"
sys.path.insert(0, str(QUI))

from dati import DATI, carica, chiave, lettera  # noqa: E402
from resa import (Resa, base_html, semplice, u_ita, u_lettera, u_lettera_ita,  # noqa: E402
                  u_tema, u_voce)

NOME_SITO = "Dizionario dialettale cerignolano"
OPERA = ("Luciano Antonellis, <i>Dizionario dialettale cerignolano etimologico e "
         "fraseologico</i>, 2ª edizione riveduta e ampliata, Cerignola 2010")

# Il libro in PDF sul sito del Comune di Cerignola: ogni voce rimanda alla sua pagina.
# Le pagine del PDF coincidono con quelle stampate.
PDF_LIBRO = ("https://comune.cerignola.fg.it/wp-content/uploads/2025/03/"
             "Dizionario-dialettale-cerignolano-2010.pdf")

TESTI = [  # (file in dati/testi, indirizzo, titolo della pagina, pagine del libro)
    # la premessa (dati/testi/premessa.md) riguarda il libro stampato: non va nel sito
    ("avvertenze", "come-si-legge/", "Come si legge", (9, 9)),        # avvertenze del libro
    ("avvertenze_sito", "avvertenze/", None, None),                   # avvertenze del sito
    ("bibliografia", "bibliografia/", None, (11, 12)),
    ("crediti", "crediti/", None, None),
]


def u_pdf(pagina: int) -> str:
    return f"{PDF_LIBRO}#page={pagina}"


def link_pdf(pagina: int | None, fine: int | None = None, testo: str | None = None) -> Markup:
    """Collegamento alla pagina del libro (si apre in una nuova scheda)."""
    if not pagina:
        return Markup("")
    if testo is None:
        testo = (f"pagine {pagina}–{fine} del libro" if fine and fine != pagina
                 else f"pagina {pagina} del libro")
    return Markup(f'<a class="pdf" href="{u_pdf(pagina)}" target="_blank" rel="noopener">'
                  f'{escape(testo)}<span class="nascosto"> (PDF, si apre in una nuova scheda)'
                  f'</span> <span aria-hidden="true">↗</span></a>')


CATEGORIE_PAROLA_DEL_GIORNO = ("s.m.", "s.f.", "v.", "agg.", "avv.", "loc.", "escl.")


def adatta_parola_del_giorno(v: dict) -> bool:
    """Parole adatte alla «parola del giorno»: con un significato proprio (non solo un
    rimando) e non nomi propri o cognomi."""
    cat = v.get("categoria") or ""
    return bool(v["significati"]) and cat.startswith(CATEGORIE_PAROLA_DEL_GIORNO)


def del_giorno(giorno: int, quanti: int) -> int:
    """Indice dell'elemento del giorno: la stessa formula è in sito.js. Il salto di 7919
    evita che giorni consecutivi diano voci vicine in ordine alfabetico."""
    return (giorno * 7919) % quanti


class Sito:
    def __init__(self, d):
        self.d = d
        self.resa = Resa(d)
        self.env = Environment(loader=FileSystemLoader(QUI / "modelli"),
                               autoescape=select_autoescape(["html"]),
                               trim_blocks=True, lstrip_blocks=True)
        self.env.globals.update(
            NOME_SITO=NOME_SITO, OPERA=Markup(OPERA), u_voce=u_voce, u_lettera=u_lettera,
            u_lettera_ita=u_lettera_ita, u_ita=u_ita, u_tema=u_tema, semplice=semplice,
            base_html=lambda s: Markup(base_html(s or "")), link_pdf=link_pdf,
        )
        self.env.globals["testo"] = self.resa.testo
        self.pagine = 0
        self.lettere_dialetto = sorted({lettera(v["lemma"]) for v in d.voci})
        self.lettere_italiano = sorted({lettera(v["lemma"]) for v in d.italiano})

    # ----------------------------------------------------------------- scrittura

    def scrivi(self, percorso: str, modello: str, **contesto) -> None:
        """Scrive `pubblico/<percorso>index.html` (o il file indicato)."""
        su_disco = unquote(percorso)  # gli indirizzi hanno gli accenti codificati (%C3%A8)
        if percorso == "" or percorso.endswith("/"):
            file = PUBBLICO / su_disco / "index.html"
        else:
            file = PUBBLICO / su_disco
        profondita = percorso.rstrip("/").count("/") + (1 if percorso.endswith("/") else 0)
        r = contesto.pop("radice", None) or "../" * profondita
        file.parent.mkdir(parents=True, exist_ok=True)
        html = self.env.get_template(modello).render(
            r=r, percorso=percorso, lettere_dialetto=self.lettere_dialetto,
            lettere_italiano=self.lettere_italiano, **contesto)
        file.write_text(html, encoding="utf-8")
        self.pagine += 1

    @staticmethod
    def markdown(testo: str) -> tuple[str, Markup]:
        """Markdown dei testi → (titolo, HTML). Il titolo è la prima riga «# …»."""
        titolo = ""
        m = re.match(r"#\s+(.+)\n", testo)
        if m:
            titolo, testo = m.group(1).strip(), testo[m.end():]
        h = markdown.markdown(testo)
        h = h.replace("{e}", '<span class="em">e</span>')
        h = re.sub(r"<h2>", '<h2 class="sezione">', h)
        return titolo, Markup(h)

    # ----------------------------------------------------------------- pagine

    def genera(self) -> None:
        d, resa = self.d, self.resa
        if PUBBLICO.exists():
            shutil.rmtree(PUBBLICO)
        PUBBLICO.mkdir()
        shutil.copytree(QUI / "statico", PUBBLICO / "statico")
        shutil.copytree(DATI / "immagini", PUBBLICO / "immagini")
        (PUBBLICO / ".nojekyll").write_text("", encoding="utf-8")  # per GitHub Pages

        proverbi = [(v, f) for v in d.voci for f in v["fraseologia"] if f["tipo"] == "proverbio"]
        espressioni = [(v, f) for v in d.voci for f in v["fraseologia"]
                       if f["tipo"] == "espressione"]
        altre_frasi = [(v, f) for v in d.voci for f in v["fraseologia"]
                       if f["tipo"] not in ("proverbio", "espressione")]

        # --- home
        # proverbio e parola del giorno: questi valgono per chi non ha JavaScript; nel browser
        # sito.js li sceglie con la stessa regola in base alla data di oggi
        giorno = int(time.time() // 86400)
        oggi = proverbi[del_giorno(giorno, len(proverbi))] if proverbi else None
        candidate = [v for v in d.voci if adatta_parola_del_giorno(v)]
        parola = candidate[del_giorno(giorno, len(candidate))] if candidate else None
        self.scrivi("", "home.html", conteggi={
            "voci": len(d.voci), "italiano": len(d.italiano), "proverbi": len(proverbi),
            "espressioni": len(espressioni), "temi": len(d.temi)},
            proverbio=oggi and {"testo": resa.testo(oggi[1]["dialetto"]), "voce": oggi[0]},
            parola=parola and {"v": parola, "grafia": Markup(base_html(parola["grafia"])),
                               "categoria": resa.testo(parola.get("categoria"), abbr=True),
                               "breve": resa.breve(parola, 160)})

        # --- dialetto → italiano: elenchi per lettera e pagine delle voci
        per_lettera = defaultdict(list)
        for v in d.voci:
            per_lettera[lettera(v["lemma"])].append(v)
        for l, voci in per_lettera.items():
            self.scrivi(u_lettera(l), "lettera.html", lettera=l, sezione="dialetto",
                        voci=[{"v": v, "grafia": Markup(base_html(v["grafia"])),
                               "categoria": resa.testo(v.get("categoria"), abbr=True),
                               "breve": resa.breve(v)} for v in voci])
        for n, v in enumerate(d.voci):
            omografi = [x for x in d.per_chiave[chiave(v["lemma"])] if x is not v]
            self.scrivi(u_voce(v["id"]), "voce.html",
                        v=v, h=resa.voce(v, "../../"), breve=resa.breve(v, 155),
                        lettera=lettera(v["lemma"]),
                        omografi=omografi,
                        italiane=resa.da_italiano.get(v["id"], []),
                        temi=resa.da_temi.get(v["id"], []),
                        immagini=resa.immagini_di.get(v["id"], []),
                        prec=d.voci[n - 1] if n else None,
                        succ=d.voci[n + 1] if n + 1 < len(d.voci) else None)

        # --- italiano → dialetto: una pagina per lettera, ogni voce con il suo «#id»
        per_lettera = defaultdict(list)
        for v in d.italiano:
            per_lettera[lettera(v["lemma"])].append(v)
        for l, voci in per_lettera.items():
            self.scrivi(u_lettera_ita(l), "lettera_italiano.html", lettera=l,
                        sezione="italiano",
                        voci=[{"v": v, "html": resa.voce_italiana(v, "../../")} for v in voci])

        # --- parole per argomento
        self.scrivi("argomenti/", "argomenti.html", temi=d.temi)
        for t in d.temi:
            self.scrivi(u_tema(t["id"]), "argomento.html", tema=t, gruppi=[
                {"titolo": g["titolo"],
                 "parole": [resa.parola(p, "../../") for p in g["parole"]]}
                for g in t["gruppi"]])

        # --- proverbi e modi di dire
        def frasi(elenco):
            return [{"v": v, "dialetto": resa.testo(f["dialetto"]),
                     "italiano": resa.testo(f.get("italiano")), "tipo": f["tipo"]}
                    for v, f in elenco]
        self.scrivi("proverbi/", "frasi.html", titolo="Proverbi", frasi=frasi(proverbi),
                    altre=frasi(altre_frasi), tipo="proverbi")
        self.scrivi("modi-di-dire/", "frasi.html", titolo="Modi di dire",
                    frasi=frasi(espressioni), altre=[], tipo="modi")

        # --- testi del libro
        for nome, indirizzo, titolo_pagina, pagine in TESTI:
            titolo, corpo = self.markdown(d.testi[nome])
            self.scrivi(indirizzo, "testo.html", titolo=titolo_pagina or titolo, corpo=corpo,
                        nome=nome, pagine=pagine)
        self.scrivi("abbreviazioni/", "abbreviazioni.html", abbreviazioni=sorted(
            d.abbreviazioni, key=lambda a: a["sigla"].lower()))
        p = d.poesia
        self.scrivi("poesia/", "poesia.html", p=p,
                    titolo_dialetto=resa.testo(p.get("titolo_dialetto")),
                    versi=[(resa.testo(x["dialetto"]), resa.testo(x["italiano"]))
                           for x in p.get("versi", [])])
        self.scrivi("illustrazioni/", "illustrazioni.html", immagini=[
            {**i, "voci_obj": [d.per_id[x] for x in i.get("voci", []) if x in d.per_id]}
            for i in d.immagini if i.get("titolo")])
        self.scrivi("cerca/", "cerca.html")
        # la pagina «non trovata» si apre a qualunque indirizzo: usa percorsi assoluti,
        # validi perché il sito sta alla radice del dominio (https://cerignolano.github.io/)
        self.scrivi("404.html", "404.html", radice="/")

        # --- dati per la ricerca e il proverbio del giorno (caricati dal browser)
        self.scrivi_json("cerca.json", self.indice_ricerca())
        self.scrivi_json("proverbi.json", [
            [str(resa.testo(f["dialetto"])), u_voce(v["id"]), str(base_html(v["grafia"]))]
            for v, f in proverbi])

    def scrivi_json(self, nome: str, dati) -> None:
        (PUBBLICO / nome).write_text(json.dumps(dati, ensure_ascii=False, separators=(",", ":")),
                                     encoding="utf-8")

    def indice_ricerca(self) -> dict:
        """Indice compatto: per ogni voce i campi su cui cercare.
        d: [id, lemma, omografo, categoria, significati, frasi, grafia, parola_del_giorno]
        (grafia con il markup {e} e ^n: serve a mostrare la «e» muta e a cercare senza di essa)
        i: [id, lemma, lettera, traduzioni]"""
        d = []
        for v in self.d.voci:
            frasi = " · ".join(semplice(f["dialetto"]) + (": " + semplice(f["italiano"])
                                                         if f.get("italiano") else "")
                               for f in v["fraseologia"])
            d.append([v["id"], v["lemma"], v.get("omografo") or 0, v.get("categoria") or "",
                      self.resa.breve(v, 400), frasi, v["grafia"],
                      1 if adatta_parola_del_giorno(v) else 0])
        i = []
        for v in self.d.italiano:
            trad = ", ".join(semplice(t["grafia"]) for t in v["traduzioni"])
            if not trad and v.get("rimandi"):
                trad = "v. " + v["rimandi"][0]["voce"]
            i.append([v["id"], v["lemma"], lettera(v["lemma"]), trad])
        return {"d": d, "i": i}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    inizio = time.time()
    d = carica()
    if d.errori:
        print(f"Ci sono {len(d.errori)} errori nei dati: il sito NON è stato generato.")
        for e in d.errori:
            print(f"  - {e}")
        return 1
    sito = Sito(d)
    sito.genera()
    dimensione = sum(f.stat().st_size for f in PUBBLICO.rglob("*") if f.is_file())
    print(f"Sito generato in pubblico/: {sito.pagine} pagine, "
          f"{dimensione / 1e6:.0f} MB, in {time.time() - inizio:.0f} secondi.")
    print(f"Voci: {len(d.voci)} dialetto → italiano, {len(d.italiano)} italiano → dialetto.")
    if d.avvisi:
        print(f"Avvisi: {len(d.avvisi)} (dettagli con controlli/verifica_dati.py)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
