"""Passo 5 — sezione italiano → dialetto e riquadri tematici.

Legge `estrazione/output/italiano_dialetto.righe.jsonl` e `…riquadri.jsonl` (prodotti da
estrai_grezzo.py) e `estrazione/output/voci_dialetto.json` (prodotto da analizza_voci.py,
serve per collegare le traduzioni alle voci dialettali). Scrive:

- `estrazione/output/voci_italiano.json`  — voci italiano → dialetto
- `estrazione/output/temi.json`           — riquadri tematici («parole per argomento»)
- `controlli/rapporto_italiano.md`        — riepilogo e casi dubbi

Convenzioni dei campi di testo: le stesse di analizza_voci.py (_corsivo_, {e}, ^n).

Uso:
    .venv/Scripts/python estrazione/analizza_italiano.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from analizza_voci import (  # noqa: E402
    GRASSETTI, Car, Testo, chiave_ordinamento, chiusa, corsivi_in, crea_id, dividi,
    markup, normalizza_spazi, ripulisci, semplice, togli_punto_finale,
)

RADICE = Path(__file__).resolve().parent.parent
OUT = RADICE / "estrazione" / "output"
RIGHE = OUT / "italiano_dialetto.righe.jsonl"
RIQUADRI = OUT / "italiano_dialetto.riquadri.jsonl"
VOCI_DIALETTO = OUT / "voci_dialetto.json"
USCITA_VOCI = OUT / "voci_italiano.json"
USCITA_TEMI = OUT / "temi.json"
RAPPORTO = RADICE / "controlli" / "rapporto_italiano.md"

# Note tra parentesi dopo una traduzione con una forma collegata: «(f.: renzajole)»
RE_NOTA_FORMA = re.compile(r"^(f|pl|arc|anche|o|mod)\s*\.?\s*:\s*", re.I)
TIPO_FORMA = {"f": "femminile", "pl": "plurale", "arc": "forma_arcaica", "anche": "variante",
              "o": "variante", "mod": "forma_moderna"}


# --------------------------------------------------------------------------- utilità

def car_da_riga(r: dict) -> list[Car]:
    return [Car(ch, p["stile"], p["tipo"]) for p in r["pezzi"] for ch in p["testo"]]


def separatore_virgola(t: Testo, k: int) -> int:
    return 1 if t.piano[k] == "," else 0


def separatore_punto_e_virgola(t: Testo, k: int) -> int:
    return 1 if t.piano[k] == ";" else 0


def separatore_doppia_barra(t: Testo, k: int) -> int:
    return 2 if t.piano.startswith("||", k) else 0


def aggiungi_elemento(elenco: list[dict], el: dict | None) -> None:
    """Aggiunge una traduzione all'elenco. Una nota rimasta sola dopo una virgola, come in
    «_cumboir{e},_ (f.: _cummair{e}_)», si riferisce alla traduzione precedente."""
    if not el:
        return
    if not el["grafia"] and elenco:
        prec = elenco[-1]
        prec["nota"] = "; ".join(x for x in (prec["nota"], el["nota"]) if x)
        prec["forme"] += el["forme"]
        prec["in_tondo"] = prec.get("in_tondo", False) or el.get("in_tondo", False)
        return
    elenco.append(el)


def analizza_elemento(t: Testo, a: int, b: int) -> dict | None:
    """Una traduzione o una parola di riquadro: testo in corsivo con eventuali note tra
    parentesi, es. «_Renzajoul{e}_ (f.: _renzajol{e}_)» o «_mand{e}_ (o: _mandell{e}_)».

    Restituisce {grafia, voce, omografo, nota, forme}."""
    piano = t.piano
    fuori: list[tuple[int, int]] = []   # tratti fuori dalle parentesi
    note: list[tuple[int, int]] = []    # contenuto delle parentesi (tonde e quadre)
    k, inizio = a, a
    while k < b:
        if piano[k] in "([":
            fuori.append((inizio, k))
            z = chiusa(piano, k) if piano[k] == "(" else piano.find("]", k, b)
            if z < 0 or z >= b:
                z = b - 1
            note.append((k + 1, z))
            k = inizio = z + 1
        else:
            k += 1
    fuori.append((inizio, b))
    grafia = " ".join(markup(t, x, y).replace("_", "").strip() for x, y in fuori
                      if piano[x:y].strip())
    grafia = re.sub(r"\s+", " ", grafia).strip(" .,;:")
    omografo = None
    m = re.search(r"\^(\d+)", grafia)
    if m:
        omografo = int(m.group(1))
        grafia = re.sub(r"\^\d+", "", grafia).strip()
    testi_note, forme = [], []
    for x, y in note:
        testo = markup(t, x, y).strip()
        mf = RE_NOTA_FORMA.match(semplice(testo))
        if mf:
            tipo = TIPO_FORMA[mf.group(1).lower()]
            for c in corsivi_in(t, x, y):
                forme.append({"tipo": tipo, "grafia": c, "voce": semplice(c)})
        testi_note.append(testo)
    if not grafia and not testi_note:
        return None
    in_tondo = sum(1 for x, y in fuori for i in range(x, y)
                   if piano[i].isalpha() and not t.corsivo(i))
    return {
        "in_tondo": in_tondo > 1,
        "grafia": grafia,
        "voce": semplice(grafia),
        "omografo": omografo,
        "nota": "; ".join(testi_note) or None,
        "forme": forme,
    }


# --------------------------------------------------------------------------- voci

def dividi_in_voci(righe: list[dict]) -> list[tuple[int, list[Car]]]:
    voci: list[tuple[int, list[Car]]] = []
    for r in righe:
        testo = r["testo"].strip()
        if not r["pezzi"] or len(testo) <= 1:
            continue
        if testo == "appendice":   # p. 397: da qui inizia l'appendice (esclusa)
            break
        car = car_da_riga(r)
        inizio_grassetto = r["pezzi"][0]["stile"] in GRASSETTI
        lemma_incompleto = voci and all(
            c.stile in GRASSETTI or not c.c.isalpha() for c in voci[-1][1])
        if inizio_grassetto and not lemma_incompleto:
            voci.append((r["pagina"], car))
        elif voci:
            voci[-1][1].append(Car(" ", "r", "testo"))
            voci[-1][1].extend(car)
    return voci


def analizza_voce(car: list[Car], pagina: int) -> dict:
    t = Testo(normalizza_spazi(car))
    piano = t.piano
    dubbi: list[str] = []

    # --- lemma italiano: il tratto iniziale in grassetto
    fine = 0
    for k, c in enumerate(t.car):
        if c.stile in GRASSETTI and not c.c.isspace():
            fine = k + 1
        elif c.c.isspace():
            continue
        else:
            break
    # una parentesi aperta in grassetto ma chiusa in tondo, es. «**acido (**di ricotta)»,
    # appartiene alla nota e non al lemma
    if piano[:fine].count("(") > piano[:fine].count(")"):
        fine = piano.rindex("(", 0, fine)
    lemma = re.sub(r"\s+", " ", piano[:fine]).strip()
    voce = {
        "id": None,
        "lemma": lemma,
        "nota": None,
        "traduzioni": [],
        "fraseologia": [],
        "rimandi": [],
        "pagina": pagina,
        "testo_originale": markup(t),
        "dubbi": dubbi,
    }
    k = fine
    while k < len(piano) and piano[k] == " ":
        k += 1

    # --- rimando: «v. abborracciare»
    m = re.match(r"v\.\s+(.+?)\.?\s*$", piano[k:])
    if m and not t.corsivo(k):
        voce["rimandi"].append({"tipo": "vedi", "voce": m.group(1).strip()})
        return voce

    # --- note prima della traduzione, es. «(di bovini e ovini)», «(med.)»
    note = []
    while k < len(piano) and piano[k] == "(":
        z = chiusa(piano, k)
        if z < 0:
            break
        # se la parentesi contiene già parole dialettali in corsivo, è parte della traduzione
        note.append(markup(t, k + 1, z).strip())
        k = z + 1
        while k < len(piano) and piano[k] == " ":
            k += 1
    if note:
        voce["nota"] = "; ".join(note)

    # --- traduzioni || modi di dire
    blocchi = dividi(t, k, len(piano), separatore_doppia_barra, fuori_parentesi=False)
    if not blocchi:
        dubbi.append("nessuna traduzione")
        return voce
    a, b = blocchi[0]
    for x, y in dividi(t, a, b, separatore_virgola):
        aggiungi_elemento(voce["traduzioni"], analizza_elemento(t, x, y))
    for a, b in blocchi[1:]:
        for x, y in dividi(t, a, b, separatore_punto_e_virgola):
            pezzo = piano[x:y]
            due_punti = pezzo.find(":")
            if due_punti >= 0:
                ita = ripulisci(markup(t, x, x + due_punti))
                dial = togli_punto_finale(ripulisci(markup(t, x + due_punti + 1, y)))
            else:
                ita, dial = None, togli_punto_finale(ripulisci(markup(t, x, y)))
            voce["fraseologia"].append({"italiano": ita, "dialetto": dial})

    if not voce["traduzioni"]:
        dubbi.append("nessuna traduzione")
    elif any(not tr["grafia"] for tr in voce["traduzioni"]):
        dubbi.append("traduzione con sola nota")
    if piano.count("(") != piano.count(")"):
        dubbi.append("parentesi non bilanciate")
    # le traduzioni sono in corsivo: una in tondo è un refuso o un errore di analisi
    if any(tr.pop("in_tondo") for tr in voce["traduzioni"]):
        dubbi.append("traduzione non in corsivo")
    return voce


def assegna_id(voci: list[dict]) -> None:
    usati: Counter = Counter()
    for v in voci:
        base = crea_id(v["lemma"])
        usati[base] += 1
        v["id"] = base if usati[base] == 1 else f"{base}-{usati[base]}"


# --------------------------------------------------------------------------- riquadri

def analizza_riquadri(righe: list[dict]) -> list[dict]:
    """Ogni riquadro: titolo in maiuscoletto centrato, poi eventuali gruppi
    «sottotitolo: parola, parola, …», oppure direttamente l'elenco di parole."""
    temi: list[dict] = []
    for r in righe:
        car = car_da_riga(r)
        sc = [c for c in car if c.stile == "sc"]
        primo_sc = car and car[0].stile == "sc"
        solo_sc = all(c.stile == "sc" for c in car if c.c.strip())
        if primo_sc and r["x"] > 150 and solo_sc:
            titolo = "".join(c.c for c in car).strip()
            temi.append({"id": crea_id(titolo), "titolo": titolo, "pagina": r["pagina"],
                         "gruppi": [], "_car": []})
            continue
        if not temi:
            continue
        tema = temi[-1]
        if primo_sc:
            # nuovo gruppo: «copricapo: …» (il «:» può essere fuori dal maiuscoletto)
            n = len(sc)
            sottotitolo = "".join(c.c for c in car[:n]).strip().rstrip(":").strip()
            resto = car[n:]
            while resto and resto[0].c in ": ":
                resto = resto[1:]
            tema["gruppi"].append({"titolo": sottotitolo, "_car": list(resto)})
        else:
            destinazione = tema["gruppi"][-1]["_car"] if tema["gruppi"] else tema["_car"]
            if destinazione:
                destinazione.append(Car(" ", "r", "testo"))
            destinazione.extend(car)
    for tema in temi:
        if tema["_car"]:
            tema["gruppi"].insert(0, {"titolo": None, "_car": tema["_car"]})
        del tema["_car"]
        for g in tema["gruppi"]:
            t = Testo(normalizza_spazi(g.pop("_car")))
            parole = []
            for x, y in dividi(t, 0, len(t), separatore_virgola):
                aggiungi_elemento(parole, analizza_elemento(t, x, y))
            for el in parole:
                el.pop("in_tondo", None)
            g["parole"] = parole
    return temi


# --------------------------------------------------------------------------- collegamenti

def collega(voci_it: list[dict], temi: list[dict], voci_dial: list[dict]) -> None:
    """Aggiunge a ogni traduzione/parola gli id delle voci dialettali corrispondenti
    (`id_voci`). Sono più di uno quando la parola ha omografi e il libro non dice quale
    si intende (es. «berrette» → berrette-1, berrette-2)."""
    per_chiave: dict[str, list[dict]] = {}
    for v in voci_dial:
        per_chiave.setdefault(chiave_ordinamento(v["lemma"]), []).append(v)

    def trova(el: dict) -> list[str]:
        candidati = per_chiave.get(chiave_ordinamento(el["voce"]), [])
        if el["omografo"]:
            candidati = [v for v in candidati if v["omografo"] == el["omografo"]] or candidati
        return [v["id"] for v in candidati]

    for v in voci_it:
        for tr in v["traduzioni"]:
            tr["id_voci"] = trova(tr) if tr["grafia"] else []
    for tema in temi:
        for g in tema["gruppi"]:
            for p in g["parole"]:
                p["id_voci"] = trova(p) if p["grafia"] else []
    lemmi_it = {chiave_ordinamento(v["lemma"]) for v in voci_it}
    for v in voci_it:
        for r in v["rimandi"]:
            if chiave_ordinamento(r["voce"]) not in lemmi_it:
                v["dubbi"].append(f"rimando a lemma italiano non trovato: {r['voce']}")


# --------------------------------------------------------------------------- rapporto

def scrivi_rapporto(voci: list[dict], temi: list[dict]) -> None:
    trad = [tr for v in voci for tr in v["traduzioni"] if tr["grafia"]]
    collegate = sum(1 for tr in trad if tr["id_voci"])
    parole = [p for t in temi for g in t["gruppi"] for p in g["parole"] if p["grafia"]]
    parole_coll = sum(1 for p in parole if p["id_voci"])
    dubbi = Counter(d.split(":")[0] for v in voci for d in v["dubbi"])
    righe = [
        "# Rapporto — italiano → dialetto e riquadri tematici",
        "",
        "Generato da `estrazione/analizza_italiano.py`. Non modificare a mano: si rigenera.",
        "",
        "## Numeri",
        "",
        f"- Voci italiane: **{len(voci)}**",
        f"- Traduzioni dialettali: {len(trad)}, di cui collegate a una voce del dizionario "
        f"dialetto → italiano: {collegate} ({collegate * 100 // max(1, len(trad))}%)",
        f"- Rimandi «v.»: {sum(len(v['rimandi']) for v in voci)}",
        f"- Modi di dire (dopo «||»): {sum(len(v['fraseologia']) for v in voci)}",
        f"- Voci con almeno un dubbio: {sum(1 for v in voci if v['dubbi'])}",
        f"- Riquadri tematici: {len(temi)}, con {len(parole)} parole, di cui collegate a una "
        f"voce: {parole_coll} ({parole_coll * 100 // max(1, len(parole))}%)",
        "",
        "## Riquadri",
        "",
        "| Riquadro | Pagina | Gruppi | Parole |",
        "|---|---|---|---|",
        *[f"| {t['titolo']} | {t['pagina']} | "
          f"{', '.join(g['titolo'] for g in t['gruppi'] if g['titolo']) or '—'} | "
          f"{sum(len(g['parole']) for g in t['gruppi'])} |" for t in temi],
        "",
        "## Dubbi per tipo",
        "",
        *[f"- {k}: {n}" for k, n in dubbi.most_common()],
        "",
    ]
    for tipo in dubbi:
        righe += [f"### {tipo}", ""]
        for v in voci:
            if any(d.startswith(tipo) for d in v["dubbi"]):
                righe.append(f"- p. {v['pagina']} · `{v['id']}` — {v['testo_originale'][:160]}")
        righe.append("")
    righe += [
        "## Traduzioni senza voce corrispondente nel dizionario dialetto → italiano",
        "",
        "Parole dialettali che compaiono come traduzione ma non sono a lemma nella prima parte "
        "(o lo sono con grafia diversa). Nel sito resteranno senza link.",
        "",
    ]
    for v in voci:
        mancanti = [tr["grafia"] for tr in v["traduzioni"] if tr["grafia"] and not tr["id_voci"]]
        if mancanti:
            righe.append(f"- p. {v['pagina']} · **{v['lemma']}** → {', '.join(mancanti)}")
    RAPPORTO.write_text("\n".join(righe) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- principale

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    righe = [json.loads(r) for r in RIGHE.read_text(encoding="utf-8").splitlines()]
    voci = [analizza_voce(car, p) for p, car in dividi_in_voci(righe)]
    assegna_id(voci)
    riquadri = [json.loads(r) for r in RIQUADRI.read_text(encoding="utf-8").splitlines()]
    temi = analizza_riquadri(riquadri)
    voci_dial = json.loads(VOCI_DIALETTO.read_text(encoding="utf-8"))
    collega(voci, temi, voci_dial)
    USCITA_VOCI.write_text(json.dumps(voci, ensure_ascii=False, indent=2), encoding="utf-8")
    USCITA_TEMI.write_text(json.dumps(temi, ensure_ascii=False, indent=2), encoding="utf-8")
    scrivi_rapporto(voci, temi)
    print(f"voci italiane: {len(voci)} (con dubbi: {sum(1 for v in voci if v['dubbi'])})")
    print(f"riquadri: {len(temi)}")
    print(f"scritto {USCITA_VOCI.relative_to(RADICE)}, {USCITA_TEMI.relative_to(RADICE)}, "
          f"{RAPPORTO.relative_to(RADICE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
