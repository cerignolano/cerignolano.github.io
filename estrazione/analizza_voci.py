"""Passi 2 e 3 — divisione in voci e scomposizione nei campi (sezione dialetto → italiano).

Legge `estrazione/output/dialetto_italiano.righe.jsonl` (prodotto da estrai_grezzo.py) e scrive:

- `estrazione/output/voci_dialetto.json`  — tutte le voci scomposte
- `controlli/rapporto_voci_dialetto.md`    — riepilogo e casi dubbi da rivedere

Convenzioni dei campi di testo (le stesse usate dal sito):
    _parola_   corsivo (in genere parole dialettali o latine)
    {e}        «e» muta (stampata in corpo minore nel libro)
    ^2         numero di omografo (in apice nel libro)

Uso:
    .venv/Scripts/python estrazione/analizza_voci.py
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
INGRESSO = RADICE / "estrazione" / "output" / "dialetto_italiano.righe.jsonl"
USCITA = RADICE / "estrazione" / "output" / "voci_dialetto.json"
RAPPORTO = RADICE / "controlli" / "rapporto_voci_dialetto.md"

CORSIVI = ("i", "bi")
GRASSETTI = ("b", "bi")


# --------------------------------------------------------------------------- caratteri

@dataclass(frozen=True)
class Car:
    c: str
    stile: str   # r, b, i, bi, sc
    tipo: str    # testo, e_muta, apice


class Testo:
    """Sequenza di caratteri con stile; `piano` è il testo semplice con gli stessi indici,
    così le espressioni regolari lavorano su `piano` e gli indici valgono anche per `car`."""

    def __init__(self, car: list[Car]):
        self.car = car
        self.piano = "".join(c.c for c in car)

    def __len__(self):
        return len(self.car)

    def corsivo(self, i: int) -> bool:
        return 0 <= i < len(self.car) and self.car[i].stile in CORSIVI


def normalizza_spazi(car: list[Car]) -> list[Car]:
    out: list[Car] = []
    for c in car:
        if c.c.isspace():
            if not out or out[-1].c == " ":
                continue
            out.append(Car(" ", c.stile, "testo"))
        else:
            out.append(c)
    while out and out[-1].c == " ":
        out.pop()
    return out


def markup(t: Testo, i: int = 0, j: int | None = None) -> str:
    """Rende t.car[i:j] con le convenzioni _corsivo_, {e}, ^n (il grassetto è ignorato)."""
    j = len(t.car) if j is None else j
    pezzi: list[list] = []  # [corsivo?, testo]
    for c in t.car[i:j]:
        s = "{e}" if c.tipo == "e_muta" else ("^" + c.c if c.tipo == "apice" else c.c)
        cors = c.stile in CORSIVI
        if c.c == " " and pezzi:
            cors = pezzi[-1][0]  # gli spazi seguono lo stile precedente
        if pezzi and pezzi[-1][0] == cors:
            pezzi[-1][1] += s
        else:
            pezzi.append([cors, s])
    out = []
    for cors, s in pezzi:
        # un corsivo fatto di sola punteggiatura (es. il punto finale) non va marcato
        if cors and any(ch.isalnum() for ch in s):
            sx = s[: len(s) - len(s.lstrip())]
            dx = s[len(s.rstrip()):]
            out.append(f"{sx}_{s.strip()}_{dx}")
        else:
            out.append(s)
    risultato = "".join(out).strip()
    # punteggiatura appesa fuori dal corsivo: «_parola._» resta com'è, ma «_ _» vuoti spariscono
    return re.sub(r"__", "", risultato)


def semplice(s: str) -> str:
    """Toglie le convenzioni di markup: «_abb{e}ng{e}^1_» → «abbenge»."""
    s = re.sub(r"\^\d+", "", s)
    return s.replace("{e}", "e").replace("_", "")


def chiave_ordinamento(s: str) -> str:
    s = unicodedata.normalize("NFD", semplice(s).lower())
    return "".join(c for c in s if c.isalpha())


def crea_id(lemma: str) -> str:
    """Identificativo stabile, usato anche nell'indirizzo della pagina della voce.
    Conserva gli accenti, che in dialetto distinguono parole diverse (a / à)."""
    s = unicodedata.normalize("NFC", lemma.lower())
    s = re.sub(r"[’'!?.,]", "", s)
    s = re.sub(r"[^\w]+", "-", s).strip("-")
    return s or "voce"


# --------------------------------------------------------------------------- vocabolario

# Abbreviazioni che possono comparire nella categoria grammaticale (subito dopo il lemma).
ABBREV_CATEGORIA = [
    "s.m.", "s.f.", "s.", "v.", "agg.", "avv.", "loc.", "escl.", "int.", "interr.",
    "p.p.", "n.pr.", "n. pr.", "pron.", "pr.", "pers.", "poss.", "pron.poss.", "indef.",
    "prep.art.", "prep.sempl.", "prep.", "art.", "sempl.", "cong.", "num.", "ord.",
    "superl.", "onom.", "pl.", "f.", "arc.", "inf.", "mus.", "volg.", "rifl.", "mod.",
    "sing.", "desueto", "desueta", "cognome", "cerignolano", "immaginario",
]
_alt = "|".join(re.escape(a) for a in sorted(ABBREV_CATEGORIA, key=len, reverse=True))
# una sequenza di abbreviazioni separate da spazi, virgole o «e»
RE_CATEGORIA = re.compile(
    rf"(?:{_alt})(?:\s*,?\s*(?:e\s+)?(?:{_alt}))*(?=[\s(|]|$)"
)
RE_RIMANDO_DI = re.compile(r"\s*di\s+")

# etimologie che rimandano a voci del dizionario stesso
RE_ETIM_INTERNA = re.compile(
    r"^(da|(?:dim|accr|dispr|apoc|afer|sinc|alter|f|pl|arc|mod|corr|incr|vezz|pegg|abbr|euf|"
    r"scherz)\.(?:\s+di)?)\b"
)

# Etichette che aprono un blocco di fraseologia dopo «||»
ETICHETTE_FRASEOLOGIA = {
    "prov.": "proverbio",
    "cant.": "cantilena",
    "filastr.": "filastrocca",
    "giaculat.": "giaculatoria",
    "sciogl.": "scioglilingua",
    "indov.": "indovinello",
    "ind.": "indovinello",
}
RE_ETICHETTA = re.compile(
    r"\s*(" + "|".join(re.escape(k) for k in ETICHETTE_FRASEOLOGIA) + r")\s*:?\s*"
)

# Note tra parentesi che sono rimandi ad altre voci
RE_NOTA_RIMANDO = re.compile(
    r"\((anche(?: nella forma)?|mod\.|f\.|pl\.|arc\.|o)\s*:\s*([^()]*)\)"
)
TIPO_NOTA = {"anche": "variante", "anche nella forma": "variante", "o": "variante",
             "mod.": "forma_moderna", "f.": "femminile", "pl.": "plurale",
             "arc.": "forma_arcaica"}


# --------------------------------------------------------------------------- utilità

def chiusa(piano: str, i: int) -> int:
    """Indice della parentesi che chiude quella aperta in i (o -1)."""
    livello = 0
    for k in range(i, len(piano)):
        if piano[k] == "(":
            livello += 1
        elif piano[k] == ")":
            livello -= 1
            if livello == 0:
                return k
    return -1


def livelli_parentesi(piano: str) -> list[int]:
    liv, out = 0, []
    for ch in piano:
        if ch == "(":
            liv += 1
        out.append(liv)
        if ch == ")":
            liv = max(0, liv - 1)
    return out


def dividi(t: Testo, i: int, j: int, condizione,
           fuori_parentesi: bool = True) -> list[tuple[int, int]]:
    """Divide t[i:j] nei punti k (fuori dalle parentesi) in cui condizione(t, k) è vera.
    condizione restituisce la lunghezza del separatore (0 = non è un separatore).

    Le parentesi si contano solo dentro t[i:j], così una parentesi lasciata aperta per
    errore nel libro non si propaga oltre il proprio blocco. Con fuori_parentesi=False si
    divide ovunque (serve per «||», che separa sempre i blocchi)."""
    liv = [0] * i + livelli_parentesi(t.piano[i:j])
    parti, inizio, k = [], i, i
    while k < j:
        n = condizione(t, k) if (liv[k] == 0 or not fuori_parentesi) else 0
        if n:
            parti.append((inizio, k))
            inizio = k + n
            k += n
        else:
            k += 1
    parti.append((inizio, j))
    return [(a, b) for a, b in parti if t.piano[a:b].strip()]


def corsivi_in(t: Testo, i: int, j: int) -> list[str]:
    """Tratti in corsivo dentro t[i:j] (es. le voci citate in un'etimologia)."""
    out, k = [], i
    while k < j:
        if t.corsivo(k) and not t.piano[k].isspace():
            a = k
            while k < j and (t.corsivo(k) or (t.piano[k] == " " and t.corsivo(k + 1))):
                k += 1
            s = markup(t, a, k).strip("_ ")
            s = s.strip(".,;:")
            if any(ch.isalpha() for ch in s):
                out.append(s)
        else:
            k += 1
    return out


def ripulisci(s: str) -> str:
    s = s.strip()
    s = re.sub(r"^[;,\s]+|[;,\s]+$", "", s)
    return s


def togli_punto_finale(s: str) -> str:
    s = s.strip()
    for fine in ("._", "."):
        if s.endswith(fine) and not s.endswith("..") and not s.endswith("…"):
            return s[: -len(fine)] + ("_" if fine == "._" else "")
    return s


# --------------------------------------------------------------------------- analisi

def separatore_significati(t: Testo, k: int) -> int:
    # «; » seguito da maiuscola = nuovo significato
    if t.piano.startswith("; ", k) and k + 2 < len(t.piano):
        ch = t.piano[k + 2]
        if ch.isupper() or (ch in "’'" and k + 3 < len(t.piano) and t.piano[k + 3].isupper()):
            return 2
    return 0


def separatore_frasi(t: Testo, k: int) -> int:
    # «; » seguito da testo in corsivo (nuova espressione dialettale)
    if t.piano.startswith(";", k):
        n = 2 if t.piano.startswith("; ", k) else 1
        if k + n < len(t.piano) and t.corsivo(k + n) and not t.piano[k + n].islower():
            return n
    return 0


def separatore_doppia_barra(t: Testo, k: int) -> int:
    return 2 if t.piano.startswith("||", k) else 0


def analizza_frase(t: Testo, a: int, b: int) -> dict:
    """«Frase dialettale: spiegazione» oppure solo «Frase».

    Il «:» separa la spiegazione solo se dopo viene testo in tondo: nei proverbi come
    «L’arte gaje giardeine: se non accugghie la sere…» anche la seconda parte è in corsivo
    e appartiene al proverbio."""
    piano = t.piano
    liv = [0] * a + livelli_parentesi(piano[a:b])
    for k in range(a, b):
        if piano[k] == ":" and liv[k] == 0 and (k + 1 >= b or piano[k + 1] == " "):
            dopo = k + 1
            while dopo < b and piano[dopo] == " ":
                dopo += 1
            if dopo < b and t.corsivo(dopo):
                continue
            dial = markup(t, a, k + 1).rstrip()
            # il «:» può essere dentro o fuori dal corsivo
            dial = re.sub(r":_$", "_", dial).rstrip(":").strip()
            ita = togli_punto_finale(ripulisci(markup(t, k + 1, b)))
            return {"dialetto": dial, "italiano": ita or None}
    return {"dialetto": togli_punto_finale(ripulisci(markup(t, a, b))), "italiano": None}


def analizza_voce(car: list[Car], pagina: int) -> dict:
    t = Testo(normalizza_spazi(car))
    piano = t.piano
    dubbi: list[str] = []

    # --- lemma: il tratto iniziale in grassetto (con eventuali apici subito dopo)
    fine = 0
    for k, c in enumerate(t.car):
        if c.stile in GRASSETTI and not c.c.isspace():
            fine = k + 1
        elif c.c.isspace() or c.tipo == "apice":
            continue
        else:
            break
    while fine < len(t.car) and t.car[fine].tipo == "apice":
        fine += 1
    lemma_mk = markup(t, 0, fine)
    lemma_mk = lemma_mk.replace("_", "")
    omografo = None
    m = re.search(r"\^(\d+)", lemma_mk)
    if m:
        omografo = int(m.group(1))
        lemma_mk = re.sub(r"\^\d+", "", lemma_mk)
    grafia = lemma_mk.strip()
    lemma = semplice(grafia)
    if any(c.stile not in GRASSETTI and not c.c.isspace() and c.tipo != "apice"
           for c in t.car[:fine]):
        dubbi.append("lemma con parti non in grassetto")

    voce = {
        "id": None,
        "lemma": lemma,
        "grafia": grafia,
        "omografo": omografo,
        "categoria": None,
        "etimologia": None,
        "significati": [],
        "fraseologia": [],
        "rimandi": [],
        "pagina": pagina,
        "testo_originale": markup(t),
        "dubbi": dubbi,
    }

    k = fine
    while k < len(piano) and piano[k] == " ":
        k += 1

    # --- voci di solo rimando: «vd. X», «v. X» (v. in tondo = vedi; in corsivo = verbo)
    m = re.match(r"(vd\.|v\s*\.)\s+", piano[k:])
    if m and (piano[k:k + 2] == "vd" or not t.corsivo(k)):
        resto = piano[k + m.end():]
        # è un rimando solo se dopo «v.» c'è soltanto la voce in corsivo
        # (altrimenti è la categoria «verbo» stampata in tondo per errore)
        solo_corsivo = all(t.corsivo(i) for i in range(k + m.end(), len(piano))
                           if piano[i].isalpha())
        if "||" not in resto and (solo_corsivo or piano[k:k + 2] == "vd"):
            bersagli = [togli_punto_finale(x) for x in corsivi_in(t, k + m.end(), len(piano))]
            if not bersagli:
                bersagli = [togli_punto_finale(resto)]
            voce["categoria"] = None
            voce["rimandi"] = [{"tipo": "vedi", "voce": semplice(b), "grafia": b}
                               for b in bersagli]
            return voce

    # --- categoria grammaticale
    m = RE_CATEGORIA.match(piano, k)
    if m:
        voce["categoria"] = re.sub(r"\s+", " ", m.group(0)).strip()
        k = m.end()
    else:
        dubbi.append("senza categoria grammaticale")

    # --- forme derivate: «f. di X», «pl. di X», «mod. di X», «arc. di X»
    m = RE_RIMANDO_DI.match(piano, k)
    if m and voce["categoria"]:
        inizio = m.end()
        # la voce di riferimento è il primo tratto in corsivo dopo «di»;
        # quello che segue (etimologia, significati, fraseologia) si analizza normalmente
        fine_rif = inizio
        while fine_rif < len(piano):
            if t.corsivo(fine_rif) or (piano[fine_rif] == " " and t.corsivo(fine_rif + 1)):
                fine_rif += 1
                continue
            # più voci: «pl. di goume e oume», «f. di x, y»
            congiunzione = re.match(r" e |, ", piano[fine_rif:])
            if congiunzione and t.corsivo(fine_rif + congiunzione.end()):
                fine_rif += congiunzione.end()
                continue
            break
        bersagli = corsivi_in(t, inizio, fine_rif)
        tipo = {"f.": "femminile", "pl.": "plurale", "mod.": "forma_moderna",
                "arc.": "forma_arcaica", "pl. arc.": "plurale"}.get(voce["categoria"],
                                                                     "forma_di")
        for b in bersagli:
            b = togli_punto_finale(b)
            voce["rimandi"].append({"tipo": tipo, "voce": semplice(b), "grafia": b})
        if not bersagli:
            dubbi.append("rimando «di» senza voce in corsivo")
        k = fine_rif

    # --- etimologia: prima parentesi subito dopo la categoria
    while k < len(piano) and piano[k] == " ":
        k += 1
    if k < len(piano) and piano[k] == "(":
        z = chiusa(piano, k)
        if z < 0:
            dubbi.append("parentesi dell'etimologia non chiusa")
        else:
            testo_etim = markup(t, k + 1, z).strip()
            etim = {"testo": testo_etim, "da_voci": []}
            if RE_ETIM_INTERNA.match(semplice(testo_etim)):
                etim["da_voci"] = [semplice(x) for x in corsivi_in(t, k + 1, z)]
            voce["etimologia"] = etim
            k = z + 1

    # --- corpo: significati || fraseologia || fraseologia …
    blocchi = dividi(t, k, len(piano), separatore_doppia_barra, fuori_parentesi=False)
    if piano[k:].strip().startswith("||"):
        blocchi = [(k, k)] + blocchi  # nessun significato, solo fraseologia
    if blocchi:
        a, b = blocchi[0]
        for sa, sb in dividi(t, a, b, separatore_significati):
            s = togli_punto_finale(ripulisci(markup(t, sa, sb)))
            if s:
                voce["significati"].append(s)
        for nota in RE_NOTA_RIMANDO.finditer(piano[a:b]):
            tipo = TIPO_NOTA.get(nota.group(1), "variante")
            na, nb = a + nota.start(2), a + nota.end(2)
            for x in corsivi_in(t, na, nb):
                voce["rimandi"].append({"tipo": tipo, "voce": semplice(x), "grafia": x})
        for a, b in blocchi[1:]:
            m = RE_ETICHETTA.match(piano, a)
            tipo = "espressione"
            if m:
                tipo = ETICHETTE_FRASEOLOGIA[m.group(1)]
                a = m.end()
            for fa, fb in dividi(t, a, b, separatore_frasi):
                frase = analizza_frase(t, fa, fb)
                if frase["dialetto"]:
                    voce["fraseologia"].append({"tipo": tipo, **frase})

    if not voce["significati"] and not voce["rimandi"]:
        dubbi.append("nessun significato")
    if piano.count("(") != piano.count(")"):
        dubbi.append("parentesi non bilanciate")
    perse = lettere_non_assegnate(voce)
    if perse > 2:
        dubbi.append(f"testo non assegnato a nessun campo ({perse} lettere)")
    return voce


def lettere_non_assegnate(voce: dict) -> int:
    """Quante lettere del testo originale non sono finite in nessun campo: serve a
    scoprire errori di analisi. Le etichette della fraseologia (prov., cant., …) e i
    segni «vd.»/«di» dei rimandi non contano."""
    parti = [voce["grafia"], voce["categoria"] or "",
             (voce["etimologia"] or {}).get("testo", ""), *voce["significati"]]
    for f in voce["fraseologia"]:
        parti += [f["dialetto"], f["italiano"] or ""]
    for r in voce["rimandi"]:
        # i rimandi presi da note dentro i significati, es. «(anche: sbiè)», sono già contati
        if not any(r["grafia"] in s for s in voce["significati"]):
            parti.append(r["grafia"])
    originale = voce["testo_originale"]
    originale = semplice(originale)
    originale = re.sub(r"(?<![^\W\d_])(" + "|".join(re.escape(e) for e in ETICHETTE_FRASEOLOGIA)
                       + r")", "", originale)
    originale = re.sub(r"(?<![^\W\d_])(vd\.|v\.|di)\s", " ", originale)
    conta = Counter(c for c in semplice(originale) if c.isalpha())
    conta.subtract(Counter(c for x in parti for c in semplice(x) if c.isalpha()))
    return sum(n for n in conta.values() if n > 0)


# --------------------------------------------------------------------------- divisione

def dividi_in_voci(righe: list[dict]) -> list[tuple[int, list[Car]]]:
    voci: list[tuple[int, list[Car]]] = []
    for r in righe:
        pezzi = r["pezzi"]
        if not pezzi:
            continue
        inizio_grassetto = pezzi[0]["stile"] in GRASSETTI
        solo_lettera = len(r["testo"].strip()) <= 1          # «A», «B», … inizio sezione
        titolo = r["testo"].strip() in ("italiano", "dialetto")
        if solo_lettera or titolo:
            continue
        car = [Car(ch, p["stile"], p["tipo"]) for p in pezzi for ch in p["testo"]]
        if inizio_grassetto:
            voci.append((r["pagina"], car))
        elif voci:
            voci[-1][1].append(Car(" ", "r", "testo"))
            voci[-1][1].extend(car)
    return voci


def assegna_id(voci: list[dict]) -> None:
    """Assegna un id unico. Gli omografi numerati nel libro ricevono il numero
    (magghie-1, magghie-2); le altre collisioni (es. «Agunije» e «agunije», «angoure» e
    «angoure!») ricevono la categoria (angoure-escl), e se non basta un numero progressivo.
    Le maiuscole non bastano a distinguere: su Windows i nomi di cartella non le distinguono.
    """
    gruppi: dict[str, list[dict]] = {}
    for v in voci:
        base = crea_id(v["lemma"])
        if v["omografo"]:
            base = f"{base}-{v['omografo']}"
        gruppi.setdefault(base, []).append(v)
    usati: set[str] = set()
    for base, gruppo in gruppi.items():
        for n, v in enumerate(gruppo):
            if n == 0:
                cand = base
            else:
                cand = f"{base}-{crea_id(v['categoria'] or 'voce')}"
            k = 2
            while cand in usati:
                cand = f"{base}-{k}"
                k += 1
            v["id"] = cand
            usati.add(cand)
        grafie = [v["grafia"] for v in gruppo]
        for v in gruppo:
            if grafie.count(v["grafia"]) > 1:
                v["dubbi"].append("lemma ripetuto con grafia identica")


def controlla_rimandi(voci: list[dict]) -> None:
    """Segna i rimandi che non corrispondono a nessun lemma. Nel sito diventeranno link
    solo quelli trovati; gli altri restano testo semplice."""
    noti = {chiave_ordinamento(v["lemma"]) for v in voci}
    for v in voci:
        espliciti = [r["voce"] for r in v["rimandi"]
                     if chiave_ordinamento(r["voce"]) not in noti]
        etimologia = [x for x in (v["etimologia"] or {}).get("da_voci", [])
                      if chiave_ordinamento(x) not in noti]
        if espliciti:
            v["rimandi_non_trovati"] = espliciti
        if etimologia:
            v["etimologie_non_trovate"] = etimologia


# --------------------------------------------------------------------------- rapporto

def scrivi_rapporto(voci: list[dict]) -> None:
    RAPPORTO.parent.mkdir(parents=True, exist_ok=True)
    tot = len(voci)
    categorie = Counter(v["categoria"] or "—" for v in voci)
    dubbi = Counter(d.split(" (")[0] for v in voci for d in v["dubbi"])
    frasi = Counter(f["tipo"] for v in voci for f in v["fraseologia"])
    con_rif_mancanti = [v for v in voci if v.get("rimandi_non_trovati")]
    con_etim_mancanti = [v for v in voci if v.get("etimologie_non_trovate")]
    righe = [
        "# Rapporto — voci dialetto → italiano",
        "",
        "Generato da `estrazione/analizza_voci.py`. Non modificare a mano: si rigenera.",
        "",
        "## Numeri",
        "",
        f"- Voci: **{tot}**",
        f"- Omografi numerati: {sum(1 for v in voci if v['omografo'])}",
        f"- Voci di solo rimando (vd./v.): "
        f"{sum(1 for v in voci if v['rimandi'] and v['rimandi'][0]['tipo'] == 'vedi')}",
        f"- Voci con etimologia: {sum(1 for v in voci if v['etimologia'])}",
        f"- Significati: {sum(len(v['significati']) for v in voci)}",
        f"- Fraseologia: {sum(frasi.values())} "
        + "(" + ", ".join(f"{k}: {n}" for k, n in frasi.most_common()) + ")",
        f"- Voci con almeno un dubbio: {sum(1 for v in voci if v['dubbi'])}",
        f"- Voci con rimandi a lemmi non trovati: {len(con_rif_mancanti)}",
        f"- Voci con etimologia «da …» verso lemmi non trovati: {len(con_etim_mancanti)}",
        "",
        "## Categorie grammaticali",
        "",
        "| Categoria | Voci |",
        "|---|---|",
        *[f"| {k} | {n} |" for k, n in categorie.most_common()],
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
    righe += ["## Rimandi a lemmi non trovati", "",
              "Rimandi espliciti (vd., v., f. di, pl. di, anche:, mod.: …) verso un lemma che "
              "non esiste con quella grafia. Spesso è una variante grafica o un refuso del "
              "libro: sono i più importanti da rivedere, perché nel sito diventano link.", ""]
    for v in voci:
        if v.get("rimandi_non_trovati"):
            righe.append(f"- p. {v['pagina']} · `{v['id']}` → "
                         f"{', '.join(v['rimandi_non_trovati'])}")
    righe += ["", "## Etimologie «da …» verso lemmi non trovati", "",
              "Meno importanti: spesso la parola d'origine non è a lemma, o è italiana/latina.",
              ""]
    for v in voci:
        if v.get("etimologie_non_trovate"):
            righe.append(f"- p. {v['pagina']} · `{v['id']}` → "
                         f"{', '.join(v['etimologie_non_trovate'])}")
    RAPPORTO.write_text("\n".join(righe) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- principale

def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    righe = [json.loads(r) for r in INGRESSO.read_text(encoding="utf-8").splitlines()]
    grezze = dividi_in_voci(righe)
    voci = [analizza_voce(car, pagina) for pagina, car in grezze]
    assegna_id(voci)
    controlla_rimandi(voci)
    USCITA.write_text(json.dumps(voci, ensure_ascii=False, indent=2), encoding="utf-8")
    scrivi_rapporto(voci)
    print(f"voci: {len(voci)}")
    print(f"con dubbi: {sum(1 for v in voci if v['dubbi'])}")
    print(f"con rimandi non trovati: {sum(1 for v in voci if v.get('rimandi_non_trovati'))}")
    print(f"con etimologie non trovate: "
          f"{sum(1 for v in voci if v.get('etimologie_non_trovate'))}")
    print(f"scritto {USCITA.relative_to(RADICE)} e {RAPPORTO.relative_to(RADICE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
