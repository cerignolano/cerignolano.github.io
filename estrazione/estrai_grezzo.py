"""Passo 1 — estrazione grezza del dizionario dal PDF.

Legge il PDF con PyMuPDF e produce, per le sezioni del dizionario, un flusso di righe
nell'ordine di lettura (colonna sinistra, poi destra), senza testatine, con:

- lo stile di ogni pezzo di testo: grassetto (b), corsivo (i), grassetto corsivo (bi),
  normale (r), maiuscoletto (sc);
- la «e» muta (stampata in corpo minore) segnata come tale;
- i numeri in apice degli omografi (es. magghie¹, magghie²) segnati come tali;
- la sillabazione di fine riga ricomposta (con elenco dei casi dubbi).

I riquadri tematici (fondo grigio) della sezione italiano → dialetto sono estratti a parte.

Uso:
    .venv/Scripts/python estrazione/estrai_grezzo.py

Scrive in `estrazione/output/` (cartella di lavoro, non è la fonte di verità dei dati).
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

import pymupdf

RADICE = Path(__file__).resolve().parent.parent
PDF = RADICE / "Dizionario-dialettale-cerignolano-2010.pdf"
USCITA = RADICE / "estrazione" / "output"

# Pagine stampate (= pagine del PDF, numerate da 1)
SEZIONI = {
    "dialetto_italiano": range(15, 260),   # 15–259
    "italiano_dialetto": range(261, 399),  # 261–398
}

Y_TESTATINA = 75        # sotto la linea orizzontale a y=72 inizia il testo
X_DIVISIONE_COLONNE = 240
CORPO_NORMALE = 10.0

TRATTINO_MORBIDO = "\u00ad"


# --------------------------------------------------------------------------- modello

@dataclass
class Pezzo:
    """Un tratto di testo con lo stesso stile.

    stile: r (normale), b (grassetto), i (corsivo), bi (grassetto corsivo), sc (maiuscoletto)
    tipo:  testo | e_muta | apice
    """
    testo: str
    stile: str
    tipo: str = "testo"


@dataclass
class Riga:
    pagina: int
    colonna: str          # "sx", "dx", "riquadro"
    x: float
    y: float
    pezzi: list[Pezzo] = field(default_factory=list)

    @property
    def testo(self) -> str:
        return "".join(p.testo for p in self.pezzi)


# --------------------------------------------------------------------------- stile

def stile_di(font: str) -> str:
    f = font.lower()
    if "sc700" in f or "boldmt-s" in f:
        return "sc"
    grassetto = "bold" in f
    corsivo = "ital" in f
    if grassetto and corsivo:
        return "bi"
    if grassetto:
        return "b"
    if corsivo:
        return "i"
    return "r"


def classifica_carattere(c: str, corpo: float, corpo_base: float) -> str:
    """Decide se un carattere stampato in corpo minore è una «e» muta o un apice."""
    if corpo >= corpo_base - 0.6:
        return "testo"
    if c.isdigit():
        return "apice"
    if c == "e" and corpo >= corpo_base * 0.7:
        return "e_muta"
    return "testo"


def unisci_pezzi(pezzi: list[Pezzo]) -> list[Pezzo]:
    """Fonde pezzi consecutivi con stesso stile e tipo (solo per il tipo «testo»).

    Gli spazi tra due pezzi di stile diverso vengono attribuiti allo stile che precede.
    """
    out: list[Pezzo] = []
    for p in pezzi:
        if not p.testo:
            continue
        if out and out[-1].stile == p.stile and out[-1].tipo == p.tipo == "testo":
            out[-1].testo += p.testo
        elif out and p.tipo == "testo" and p.testo.isspace() and out[-1].tipo == "testo":
            out[-1].testo += p.testo
        else:
            out.append(Pezzo(p.testo, p.stile, p.tipo))
    return out


def testo_linea(linea: dict) -> str:
    return "".join(c["c"] for s in linea["spans"] for c in s["chars"])


def riga_da_pymupdf(linea: dict, pagina: int, colonna: str) -> Riga:
    """Costruisce una Riga dai caratteri («rawdict») di una linea PyMuPDF.

    Il PDF contiene a volte spazi «fantasma» a larghezza zero dentro le parole
    (es. «c a dute», «Ele na»): uno spazio seguito da un carattere che inizia nello stesso
    punto in cui inizia lo spazio non è un vero spazio e viene scartato.
    """
    caratteri = [(c, s) for s in linea["spans"] for c in s["chars"]]
    lettere = [s["size"] for c, s in caratteri if c["c"].isalpha()]
    corpo_base = max(lettere) if lettere else CORPO_NORMALE
    pezzi: list[Pezzo] = []
    for k, (c, s) in enumerate(caratteri):
        ch = c["c"]
        if ch == TRATTINO_MORBIDO:
            continue
        if ch == " " and k + 1 < len(caratteri):
            seguente = caratteri[k + 1][0]
            if seguente["c"] != " " and seguente["bbox"][0] <= c["bbox"][0] + 0.5:
                continue
        stile = stile_di(s["font"])
        # nel maiuscoletto le minuscole sono stampate più piccole: non sono «e» mute
        if ch == " " or stile == "sc":
            tipo = "testo"
        else:
            tipo = classifica_carattere(ch, s["size"], corpo_base)
        pezzi.append(Pezzo(ch, stile, tipo))
    x0, y0, _, _ = linea["bbox"]
    return Riga(pagina, colonna, round(x0, 1), round(y0, 1), unisci_pezzi(pezzi))


# --------------------------------------------------------------------------- pagina

def riquadri_grigi(page: pymupdf.Page) -> list[pymupdf.Rect]:
    """Rettangoli con riempimento (i riquadri tematici)."""
    rett = []
    for d in page.get_drawings():
        if d.get("fill") is not None and d["rect"].width > 100 and d["rect"].height > 20:
            rett.append(d["rect"])
    return rett


def dentro(bbox, rect: pymupdf.Rect) -> bool:
    x0, y0, x1, y1 = bbox
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return rect.x0 - 1 <= cx <= rect.x1 + 1 and rect.y0 - 1 <= cy <= rect.y1 + 1


def estrai_pagina(page: pymupdf.Page, numero: int) -> tuple[list[Riga], list[Riga], list[str]]:
    """Restituisce (righe di testo in ordine di lettura, righe dei riquadri, testatina)."""
    riquadri = riquadri_grigi(page)
    sx, dx, box, testatina = [], [], [], []
    dati = page.get_text("rawdict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)
    for blocco in dati["blocks"]:
        if blocco["type"] != 0:
            continue
        for linea in blocco["lines"]:
            if not testo_linea(linea).strip():
                continue
            x0, y0, x1, y1 = linea["bbox"]
            if y1 < Y_TESTATINA:
                testatina.append(testo_linea(linea))
                continue
            if any(dentro(linea["bbox"], r) for r in riquadri):
                box.append(riga_da_pymupdf(linea, numero, "riquadro"))
            elif x0 < X_DIVISIONE_COLONNE:
                sx.append(riga_da_pymupdf(linea, numero, "sx"))
            else:
                dx.append(riga_da_pymupdf(linea, numero, "dx"))
    for col in (sx, dx, box):
        col.sort(key=lambda r: (round(r.y), r.x))
    return sx + dx, box, testatina


# --------------------------------------------------------------------------- sillabazione

PAROLA_FINALE = re.compile(r"(\S+)-$")
PAROLA_INIZIALE = re.compile(r"^(\S+)")


# Trattini a fine riga che sono veri trattini, anche se la riga seguente inizia in minuscolo
# e la forma composta non compare altrove (trovati rivedendo i casi uno per uno).
TRATTINI_VERI = {
    ("maggio", "vico"),   # p. 308, «via XXIV Maggio-vico V Addolorata»
}

PAROLA_CON_TRATTINO = re.compile(r"([\w’']+)-([\w’']+)")


def pulita(s: str) -> str:
    return re.sub(r"[^\w’']", "", s).lower()


def forme_con_trattino(righe: list[Riga]) -> set[str]:
    """Parole composte con trattino che compaiono dentro una riga (es. «mo-moue»)."""
    forme = set()
    for r in righe:
        for a, b in PAROLA_CON_TRATTINO.findall(r.testo):
            forme.add(f"{a.lower()}-{b.lower()}")
    return forme


def ricomponi_sillabazione(righe: list[Riga], composte: set[str]) -> tuple[list[Riga], list[dict]]:
    """Unisce le parole spezzate a fine riga.

    Regola: se una riga finisce con «-» preceduto da una lettera e la riga seguente inizia
    con una lettera minuscola, il trattino è di sillabazione e va tolto; la parte iniziale
    della riga seguente viene spostata in coda alla riga precedente.

    Eccezioni, in cui il trattino si conserva:
    - reduplicazioni (es. «àbele-» + «àbele»);
    - composti che altrove nel libro compaiono con il trattino (es. «mo-moue»).
    Tutti i casi vengono registrati per la revisione.
    """
    casi = []
    for i in range(len(righe) - 1):
        a, b = righe[i], righe[i + 1]
        if not a.pezzi or not b.pezzi:
            continue
        ultimo = a.pezzi[-1]
        testo_a = a.testo.rstrip()
        if not testo_a.endswith("-") or len(testo_a) < 2 or not testo_a[-2].isalpha():
            continue
        testo_b = b.testo
        if not testo_b or not (testo_b[0].isalpha() and testo_b[0].islower()):
            continue
        m_a = PAROLA_FINALE.search(testo_a)
        m_b = PAROLA_INIZIALE.match(testo_b)
        prima = m_a.group(1) if m_a else ""
        dopo = m_b.group(1) if m_b else ""
        reduplicazione = (pulita(prima) == pulita(dopo)
                          or f"{pulita(prima)}-{pulita(dopo)}" in composte
                          or (pulita(prima), pulita(dopo)) in TRATTINI_VERI)
        # togli il trattino finale dalla riga a (dall'ultimo pezzo non vuoto)
        while a.pezzi and not a.pezzi[-1].testo.strip():
            a.pezzi.pop()
        ultimo = a.pezzi[-1]
        ultimo.testo = ultimo.testo.rstrip()
        if not reduplicazione:
            ultimo.testo = ultimo.testo[:-1]
        # sposta in coda ad a i pezzi di b fino al primo spazio
        spostati = []
        while b.pezzi:
            p = b.pezzi[0]
            if " " in p.testo:
                k = p.testo.index(" ")
                if k > 0:
                    spostati.append(Pezzo(p.testo[:k], p.stile, p.tipo))
                p.testo = p.testo[k + 1:]
                if not p.testo:
                    b.pezzi.pop(0)
                break
            spostati.append(b.pezzi.pop(0))
        a.pezzi = unisci_pezzi(a.pezzi + spostati)
        casi.append({
            "pagina": a.pagina,
            "prima": prima,
            "dopo": dopo,
            "risultato": (prima + "-" + dopo) if reduplicazione else (prima + dopo),
            "trattino_conservato": reduplicazione,
        })
    return [r for r in righe if r.pezzi], casi


# --------------------------------------------------------------------------- rappresentazione

def in_markup(pezzi: list[Pezzo]) -> str:
    """Rappresentazione leggibile e compatta, usata per i controlli a occhio e dai passi
    successivi: **grassetto**, _corsivo_, ***grassetto corsivo***, [sc]maiuscoletto[/sc],
    «e» muta come {e}, apice come ^1.
    """
    out = []
    for p in pezzi:
        if p.tipo == "e_muta":
            t = "".join("{%s}" % c for c in p.testo)
        elif p.tipo == "apice":
            t = "^" + p.testo
        else:
            t = p.testo
        out.append((p.stile, t))
    # raggruppa per stile, ignorando le differenze di tipo
    gruppi: list[list] = []
    for stile, t in out:
        if gruppi and gruppi[-1][0] == stile:
            gruppi[-1][1] += t
        else:
            gruppi.append([stile, t])
    risultato = []
    segni = {"b": "**", "i": "_", "bi": "***"}
    for stile, t in gruppi:
        if stile in segni and t.strip():
            s = segni[stile]
            sx = t[: len(t) - len(t.lstrip())]
            dx = t[len(t.rstrip()):]
            risultato.append(f"{sx}{s}{t.strip()}{s}{dx}")
        elif stile == "sc" and t.strip():
            risultato.append(f"[sc]{t}[/sc]")
        else:
            risultato.append(t)
    return "".join(risultato)


def testo_semplice(pezzi: list[Pezzo]) -> str:
    return "".join(p.testo if p.tipo != "apice" else "" for p in pezzi)


# --------------------------------------------------------------------------- principale

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    USCITA.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    riepilogo = {}
    for nome, pagine in SEZIONI.items():
        righe: list[Riga] = []
        riquadri: list[Riga] = []
        testatine = {}
        for n in pagine:
            r, box, testa = estrai_pagina(doc[n - 1], n)
            righe += r
            riquadri += box
            testatine[n] = testa
        composte = forme_con_trattino(righe + riquadri)
        righe, casi = ricomponi_sillabazione(righe, composte)
        riquadri, casi_box = ricomponi_sillabazione(riquadri, composte)

        def scrivi(percorso: Path, elenco: list[Riga]):
            with percorso.open("w", encoding="utf-8") as f:
                for r in elenco:
                    voce = {
                        "pagina": r.pagina,
                        "colonna": r.colonna,
                        "x": r.x,
                        "y": r.y,
                        "testo": testo_semplice(r.pezzi),
                        "markup": in_markup(r.pezzi),
                        "pezzi": [asdict(p) for p in r.pezzi],
                    }
                    f.write(json.dumps(voce, ensure_ascii=False) + "\n")

        scrivi(USCITA / f"{nome}.righe.jsonl", righe)
        with (USCITA / f"{nome}.markup.txt").open("w", encoding="utf-8") as f:
            pagina_corrente = None
            for r in righe:
                if r.pagina != pagina_corrente:
                    f.write(f"\n===== pagina {r.pagina} =====\n")
                    pagina_corrente = r.pagina
                f.write(in_markup(r.pezzi) + "\n")
        if riquadri:
            scrivi(USCITA / f"{nome}.riquadri.jsonl", riquadri)
        (USCITA / f"{nome}.sillabazione.json").write_text(
            json.dumps(casi + casi_box, ensure_ascii=False, indent=2), encoding="utf-8")
        (USCITA / f"{nome}.testatine.json").write_text(
            json.dumps(testatine, ensure_ascii=False, indent=2), encoding="utf-8")

        n_emute = sum(1 for r in righe for p in r.pezzi if p.tipo == "e_muta")
        n_apici = sum(1 for r in righe for p in r.pezzi if p.tipo == "apice")
        riepilogo[nome] = {
            "pagine": f"{pagine.start}–{pagine.stop - 1}",
            "righe": len(righe),
            "righe_riquadri": len(riquadri),
            "e_mute": n_emute,
            "apici": n_apici,
            "sillabazioni_ricomposte": len(casi) + len(casi_box),
            "trattini_conservati": sum(c["trattino_conservato"] for c in casi + casi_box),
        }
    (USCITA / "riepilogo.json").write_text(
        json.dumps(riepilogo, ensure_ascii=False, indent=2), encoding="utf-8")
    for nome, dati in riepilogo.items():
        print(f"[{nome}]")
        for k, v in dati.items():
            print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
