"""Passo 6 — testi introduttivi, abbreviazioni, bibliografia, poesia, crediti e illustrazioni.

Scrive in `estrazione/output/testi/` e `estrazione/output/immagini/`:

- `premessa.md`        (p. 7)
- `avvertenze.md`      (p. 9)
- `abbreviazioni.json` (p. 10)   [{sigla, significato}]
- `bibliografia.md`    (pp. 11–12)
- `poesia.json`        (pp. 423–431) versi dialettali e traduzione, allineati
- `crediti.md`         (pp. 3, 4, 432)
- `immagini/*.png|jpg` copertina, quarta di copertina e le 5 illustrazioni interne

Convenzioni nei testi Markdown: `_corsivo_`, `**grassetto**`, `{e}` per la «e» muta (come nei
dati delle voci), `<span class="sc">…</span>` per il maiuscoletto (nomi degli autori).

Uso:
    .venv/Scripts/python estrazione/estrai_testi.py
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))

from estrai_grezzo import in_markup, riga_da_pymupdf, testo_linea  # noqa: E402

RADICE = Path(__file__).resolve().parent.parent
PDF = RADICE / "Dizionario-dialettale-cerignolano-2010.pdf"
OUT_TESTI = RADICE / "estrazione" / "output" / "testi"
OUT_IMMAGINI = RADICE / "estrazione" / "output" / "immagini"

Y_TESTATINA = 75


@dataclass
class Linea:
    x: float
    y: float
    corpo: float
    md: str        # markup: **grassetto**, _corsivo_, {e}, [sc]…[/sc]
    testo: str


def linee(doc: pymupdf.Document, n: int, salta_testatina: bool = True) -> list[Linea]:
    out = []
    dati = doc[n - 1].get_text("rawdict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)
    for b in dati["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            t = testo_linea(l)
            if not t.strip():
                continue
            x0, y0, x1, y1 = l["bbox"]
            if salta_testatina and y1 < Y_TESTATINA:
                continue
            riga = riga_da_pymupdf(l, n, "")
            corpo = max(s["size"] for s in l["spans"])
            md = in_markup(riga.pezzi).replace("\t", " ").rstrip()
            out.append(Linea(round(x0, 1), round(y0, 1), corpo, md, t))
    out.sort(key=lambda l: (l.y, l.x))
    return out


def sc_in_html(s: str) -> str:
    return re.sub(r"\[sc\](.*?)\[/sc\]",
                  lambda m: f'<span class="sc">{m.group(1).strip()}</span>'
                  + (" " if m.group(1).endswith(" ") else ""), s)


# Composti con trattino a fine riga che non si riconoscono automaticamente (trovati a mano)
TRATTINI_VERI = {("calabro", "reggino")}


def parole_note(righe: list[str]) -> set[str]:
    """Parole che compaiono intere nel testo: servono a capire se un trattino a fine riga è
    vero. Non contano i pezzi di parola spezzata: l'ultima parola di una riga che finisce
    con «-» e la prima parola della riga che la segue."""
    note = set()
    spezzata = False
    for r in righe:
        r = r.replace("{e}", "e")
        r = re.sub(r"[_*]|\[/?sc\]", "", r).strip()
        parole = re.findall(r"[\w’']+", r)
        finisce_spezzata = r.endswith("-")
        if spezzata and parole:
            parole = parole[1:]
        if finisce_spezzata and parole:
            parole = parole[:-1]
        note.update(x.lower() for x in parole)
        spezzata = finisce_spezzata
    return note


def unisci_righe(righe: list[str], note: set[str] | None = None) -> str:
    """Unisce le righe di un paragrafo ricomponendo le parole spezzate a fine riga.

    Il trattino a fine riga si toglie (sillabazione), tranne quando unisce due parole che
    esistono intere nel testo, es. «italiano-» + «espagnol», o quando la riga seguente inizia
    con la maiuscola, es. «Sant’Angelo-» + «Mattinata»: in quei casi è un vero trattino."""
    note = note if note is not None else parole_note(righe)
    testo = ""
    for r in righe:
        r = r.strip()
        if not testo:
            testo = r
            continue
        m = re.search(r"([\w’']+)-(_?)$", testo)
        if m:
            corsivo_aperto = m.group(2) == "_"
            seguito = r[1:] if (corsivo_aperto and r.startswith("_")) else r
            primo = re.match(r"[\w’']+", seguito)
            dopo = primo.group(0) if primo else ""
            prima = m.group(1)
            vero = (dopo[:1].isupper()
                    or (prima.lower() in note and dopo.lower() in note)
                    or (prima.lower(), dopo.lower()) in TRATTINI_VERI)
            base = testo[: m.end(1)]
            if corsivo_aperto and not r.startswith("_"):
                seguito = "_" + seguito   # il corsivo si chiude qui: va richiuso dopo
                base += "_"
            testo = base + ("-" if vero else "") + seguito
        else:
            testo += " " + r
    # corsivi che si chiudono e riaprono a cavallo di riga: «_abc_ _def_» → «_abc def_»
    testo = re.sub(r"_ _", " ", testo)
    return re.sub(r"\s+", " ", testo).strip()


def titolo_pagina(ll: list[Linea]) -> tuple[str | None, list[Linea]]:
    """Il titolo della pagina (in maiuscoletto, es. «premessa») e le righe rimanenti."""
    for l in ll:
        if l.md.startswith("[sc]") and l.md.endswith("[/sc]") and l.y < 100:
            return l.testo.strip(), [x for x in ll if x is not l]
    return None, ll


# --------------------------------------------------------------------------- testi

def premessa(doc) -> str:
    _, ll = titolo_pagina(linee(doc, 7))
    paragrafi, corrente, firma = [], [], []
    for l in ll:
        if l.x > 250:                       # firma, allineata a destra
            firma.append(l.md)
            continue
        if l.x > 60 and corrente:           # rientro di prima riga = nuovo paragrafo
            paragrafi.append(unisci_righe(corrente))
            corrente = []
        corrente.append(l.md)
    if corrente:
        paragrafi.append(unisci_righe(corrente))
    testo = "# Premessa\n\n" + "\n\n".join(paragrafi) + "\n"
    if firma:
        testo += "\n" + "  \n".join(f.strip() for f in firma) + "\n"
    return testo


def avvertenze(doc) -> str:
    _, ll = titolo_pagina(linee(doc, 9))
    punti, corrente = [], []
    for l in ll:
        if l.md.strip() in ("•", "• "):
            continue
        if l.x < 66 and corrente:          # la prima riga di ogni punto parte da x≈65
            punti.append(unisci_righe(corrente))
            corrente = []
        corrente.append(l.md)
    if corrente:
        punti.append(unisci_righe(corrente))
    return "# Avvertenze\n\n" + "\n".join(f"- {p}" for p in punti) + "\n"


def abbreviazioni(doc) -> list[dict]:
    """Tabella su due colonne: sigla (x≈48 / 247) e significato (x≈123 / 322), sulla stessa
    riga. Si abbinano per colonna e per altezza."""
    _, ll = titolo_pagina(linee(doc, 10))
    voci = []
    for x_sigla, x_sign in ((48, 123), (247, 322)):
        sigle = [l for l in ll if abs(l.x - x_sigla) < 5]
        significati = [l for l in ll if abs(l.x - x_sign) < 5]
        for s in sigle:
            vicini = [m for m in significati if abs(m.y - s.y) < 3]
            if len(vicini) != 1:
                raise ValueError(f"abbreviazione senza significato: {s.testo!r}")
            voci.append({"sigla": s.testo.strip(), "significato": vicini[0].testo.strip()})
    return voci


def bibliografia(doc) -> str:
    """Ogni opera inizia al margine (x≈48 o 247); le righe seguenti sono rientrate."""
    parti = []
    # le righe vanno date in ordine di lettura: prima la colonna sinistra, poi la destra
    note = parole_note([l.md for n in (11, 12)
                        for l in sorted(linee(doc, n), key=lambda l: (l.x >= 240, l.y))])
    for n in (11, 12):
        titolo, ll = titolo_pagina(linee(doc, n))
        sinistra = [l for l in ll if l.x < 240]
        destra = [l for l in ll if l.x >= 240]
        opere, corrente = [], []
        for colonna, margine in ((sinistra, 48), (destra, 247)):
            for l in colonna:
                if abs(l.x - margine) < 4 and corrente:
                    opere.append(unisci_righe(corrente, note))
                    corrente = []
                corrente.append(l.md)
        if corrente:
            opere.append(unisci_righe(corrente, note))
        titolo_md = titolo[0].upper() + titolo[1:] if titolo else ""
        parti.append(f"## {titolo_md}\n\n" + "\n".join(f"- {sc_in_html(o)}" for o in opere))
    return "# Bibliografia\n\n" + "\n\n".join(parti) + "\n"


def poesia(doc) -> dict:
    """Versi dialettali a sinistra, traduzione italiana a destra alla stessa altezza."""
    testa = [l for l in linee(doc, 423) if l.y < 110]
    titolo_dial = next(l.md for l in testa if l.x < 240 and "matr" in l.testo)
    titolo_ita = next(l.md for l in testa if l.x >= 240)
    autore = next(l.testo for l in testa if l.testo.strip().startswith("di "))
    versi = []
    problemi = []
    traduttore = None
    for n in range(423, 432):
        ll = [l for l in linee(doc, n) if not (n == 423 and l.y < 110)]
        sx = [l for l in ll if l.x < 240]
        dx = [l for l in ll if l.x >= 240]
        usati = set()
        for l in sx:
            if l.testo.strip().startswith("(traduzione di"):
                traduttore = l.testo.strip()[len("(traduzione di"):].strip(" )")
                continue
            vicini = [m for m in dx if abs(m.y - l.y) < 4 and id(m) not in usati]
            if len(vicini) == 1:
                usati.add(id(vicini[0]))
                versi.append({"dialetto": l.md.strip().strip("_").strip(),
                              "italiano": vicini[0].md.strip(), "pagina": n})
            else:
                problemi.append((n, l.testo))
                versi.append({"dialetto": l.md.strip().strip("_").strip(), "italiano": None,
                              "pagina": n})
        for m in dx:
            if id(m) not in usati:
                if m.testo.strip().startswith("(traduzione di"):
                    traduttore = m.testo.strip()[len("(traduzione di"):].strip(" )")
                else:
                    problemi.append((n, m.testo))
    if problemi:
        print("  versi non abbinati:", problemi)
    return {
        "titolo_dialetto": titolo_dial.strip("*_ "),
        "titolo_italiano": titolo_ita.strip("*_ "),
        "autore": autore.strip()[3:],
        "traduttore": traduttore,
        "versi": versi,
    }


def crediti(doc) -> str:
    scheda = linee(doc, 4)
    stampa = linee(doc, 432)

    def a_capo(blocco: list[Linea]) -> str:
        """Blocco con gli a capo del libro (scheda catalografica, collaboratori)."""
        return "  \n".join(re.sub(r"\^(\d)", r"\1", l.md).strip() for l in blocco)

    def dividi_blocchi(ll: list[Linea], soglia: float = 14) -> list[list[Linea]]:
        out, corrente, y_prec = [], [], None
        for l in ll:
            if y_prec is not None and l.y - y_prec > soglia and corrente:
                out.append(corrente)
                corrente = []
            corrente.append(l)
            y_prec = l.y
        if corrente:
            out.append(corrente)
        return out

    bl = dividi_blocchi(scheda)
    # blocchi: 0 scheda catalografica, 1 collaboratori, poi prosa (prima edizione, autore)
    righe = [
        "# Crediti",
        "",
        "## L'opera",
        "",
        "Luciano Antonellis, _Dizionario dialettale cerignolano etimologico e fraseologico_, "
        "seconda edizione riveduta e ampliata, Cerignola 2010.",
        "",
        "## Scheda catalografica",
        "",
        a_capo(bl[0]),
        "",
        "## Collaboratori",
        "",
        a_capo(bl[1]),
        "",
        *[x for b in bl[2:-1] for x in (unisci_righe([l.md for l in b]), "")],
        "## L'autore",
        "",
        unisci_righe([l.md for l in bl[-1]]),
        "",
        "## Stampa",
        "",
        unisci_righe([l.md for l in stampa]),
        "",
    ]
    return "\n".join(righe)


# --------------------------------------------------------------------------- immagini

# Titoli (stampati dentro le illustrazioni) e descrizioni per chi non vede l'immagine.
# Scritti guardando le immagini; i significati vengono dalle voci del dizionario.
IMMAGINI = {
    1: ("copertina", None,
        "Copertina del libro: su fondo blu e azzurro, il nome Luciano Antonellis e il titolo "
        "«Dizionario dialettale cerignolano», seconda edizione riveduta e ampliata, "
        "Cerignola 2010."),
    102: ("illustrazione-p102", "’U firracavadde",
          "Il maniscalco: i suoi attrezzi (tenaglie, pinze, martello, incudine su un ceppo, "
          "ferro di cavallo) e, sotto, il maniscalco che ferra lo zoccolo di un cavallo "
          "tenuto da un aiutante."),
    135: ("illustrazione-p135", "’U maste carrijre",
          "Il carradore: i suoi attrezzi e un artigiano al lavoro su una grande ruota di "
          "legno da carro."),
    166: ("illustrazione-p166", "’U panareddoire",
          "Il panieraio: un salice, i rami da intrecciare e alcuni cesti finiti; sotto, il "
          "panieraio seduto per terra che intreccia un cesto."),
    214: ("illustrazione-p214", "’U seddoire",
          "Il sellaio: una pelle di vacca, gli attrezzi del mestiere (lesina, spago, pinze) "
          "e, sotto, il sellaio seduto al suo banco che lavora a una sella."),
    219: ("illustrazione-p219", "I firre du sfussatoure",
          "Gli attrezzi dello sfossatore, addetto alle fosse da grano: una lunga asta, "
          "zappone, pala e scopa; sotto, la sezione di una fossa con i recipienti."),
    434: ("quarta-di-copertina", None,
          "Quarta di copertina: fondo blu e azzurro, senza testo."),
}


# Voci del dizionario (id) illustrate da ciascuna immagine: nel sito l'illustrazione
# comparirà anche nella pagina di queste voci. «carrijre» non è a lemma.
VOCI_ILLUSTRATE = {
    102: ["firracavadde"],
    135: ["maste"],
    166: ["panareddoire"],
    214: ["seddoire"],
    219: ["sfussatoure", "firre-1"],
}


def estrai_immagini(doc) -> list[dict]:
    OUT_IMMAGINI.mkdir(parents=True, exist_ok=True)
    elenco = []
    for n, (nome, titolo, descrizione) in IMMAGINI.items():
        # ogni immagine occupa l'intera pagina: si disegna la pagina alla risoluzione
        # dell'immagine originale (le illustrazioni sono in uno spazio colore DeviceN,
        # che non si può salvare direttamente in PNG)
        (info,) = doc[n - 1].get_images(full=True)
        orig = pymupdf.Pixmap(doc, info[0])
        grigio = orig.n - orig.alpha == 1
        pagina = doc[n - 1]
        dpi = round(orig.width / pagina.rect.width * 72)
        pix = pagina.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY if grigio else pymupdf.csRGB)
        percorso = OUT_IMMAGINI / f"{nome}.png"
        pix.save(percorso)
        elenco.append({"file": percorso.name, "pagina": n, "titolo": titolo,
                       "descrizione": descrizione, "voci": VOCI_ILLUSTRATE.get(n, []),
                       "larghezza": pix.width,
                       "altezza": pix.height})
    return elenco


# --------------------------------------------------------------------------- principale

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    OUT_TESTI.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)

    def scrivi(nome: str, contenuto):
        percorso = OUT_TESTI / nome
        if isinstance(contenuto, str):
            percorso.write_text(contenuto, encoding="utf-8")
        else:
            percorso.write_text(json.dumps(contenuto, ensure_ascii=False, indent=2),
                                encoding="utf-8")
        print(f"  {percorso.relative_to(RADICE)}")

    scrivi("premessa.md", premessa(doc))
    scrivi("avvertenze.md", avvertenze(doc))
    abbr = abbreviazioni(doc)
    scrivi("abbreviazioni.json", abbr)
    scrivi("bibliografia.md", bibliografia(doc))
    p = poesia(doc)
    scrivi("poesia.json", p)
    scrivi("crediti.md", crediti(doc))
    imm = estrai_immagini(doc)
    scrivi("immagini.json", imm)
    print(f"abbreviazioni: {len(abbr)}, versi: {len(p['versi'])}, immagini: {len(imm)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
