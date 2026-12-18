"""Caricamento e verifica dei dati in `dati/`.

Usato dal generatore del sito e da `controlli/verifica_dati.py`. Gli errori bloccano la
generazione del sito (es. un file JSON rovinato, due voci con lo stesso id); gli avvisi no
(es. un rimando a una parola che non è a lemma).
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
DATI = RADICE / "dati"


class ErroreDati(Exception):
    pass


@dataclass
class Dati:
    voci: list[dict]                 # dialetto → italiano, in ordine alfabetico del libro
    italiano: list[dict]             # italiano → dialetto
    temi: list[dict]
    abbreviazioni: list[dict]
    poesia: dict
    immagini: list[dict]
    testi: dict[str, str]            # nome → Markdown
    errori: list[str] = field(default_factory=list)
    avvisi: list[str] = field(default_factory=list)

    # indici calcolati
    per_id: dict[str, dict] = field(default_factory=dict)
    per_chiave: dict[str, list[dict]] = field(default_factory=dict)


# --------------------------------------------------------------------------- normalizzazione

def chiave(s: str) -> str:
    """Forma per confronti e ricerca: minuscolo, senza accenti, apostrofi, markup e
    numeri di omografo («’Ngapp{e}^2» → «ngappe»)."""
    s = re.sub(r"\^\d+", "", s or "").replace("{e}", "e").replace("_", "")
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if c.isalnum())


def lettera(lemma: str) -> str:
    s = unicodedata.normalize("NFD", lemma.lower())
    for c in s:
        if "a" <= c <= "z":
            return c
    return "altro"


# --------------------------------------------------------------------------- caricamento

def _leggi_json(percorso: Path, errori: list[str]):
    try:
        return json.loads(percorso.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        errori.append(f"{percorso.relative_to(RADICE)}, riga {e.lineno}, colonna {e.colno}: "
                      f"il file non è un JSON valido ({e.msg}). Controlla virgole, "
                      f"virgolette e parentesi vicino a quel punto.")
    except FileNotFoundError:
        errori.append(f"{percorso.relative_to(RADICE)}: file mancante.")
    return None


def _leggi_cartella(cartella: Path, errori: list[str]) -> list[dict]:
    voci = []
    for f in sorted(cartella.glob("*.json")):
        contenuto = _leggi_json(f, errori)
        if contenuto is None:
            continue
        if not isinstance(contenuto, list):
            errori.append(f"{f.relative_to(RADICE)}: deve contenere un elenco [ … ] di voci.")
            continue
        for v in contenuto:
            if isinstance(v, dict):
                v["_file"] = f.relative_to(RADICE).as_posix()
                voci.append(v)
            else:
                errori.append(f"{f.relative_to(RADICE)}: ogni voce deve essere un oggetto {{ … }}.")
    return voci


def carica() -> Dati:
    errori: list[str] = []
    voci = _leggi_cartella(DATI / "voci", errori)
    italiano = _leggi_cartella(DATI / "italiano", errori)
    testi = {}
    for f in sorted((DATI / "testi").glob("*.md")):
        testi[f.stem] = f.read_text(encoding="utf-8")
    d = Dati(
        voci=voci,
        italiano=italiano,
        temi=_leggi_json(DATI / "temi.json", errori) or [],
        abbreviazioni=_leggi_json(DATI / "abbreviazioni.json", errori) or [],
        poesia=_leggi_json(DATI / "poesia.json", errori) or {},
        immagini=_leggi_json(DATI / "immagini.json", errori) or [],
        testi=testi,
        errori=errori,
    )
    if not errori:
        verifica(d)
    return d


# --------------------------------------------------------------------------- verifica

CAMPI_VOCE = {"id": str, "lemma": str, "grafia": str, "significati": list,
              "fraseologia": list, "rimandi": list}
CAMPI_ITALIANO = {"id": str, "lemma": str, "traduzioni": list, "fraseologia": list,
                  "rimandi": list}
RE_ID = re.compile(r"^[\w-]+$")


def _markup_ok(s) -> bool:
    if not isinstance(s, str):
        return True
    if s.count("_") % 2:
        return False
    senza_e = s.replace("{e}", "")
    return "{" not in senza_e and "}" not in senza_e


def _testi_di(v: dict) -> list[str]:
    out = [v.get("grafia"), v.get("categoria")]
    if v.get("etimologia"):
        out.append(v["etimologia"].get("testo"))
    out += v.get("significati", [])
    for f in v.get("fraseologia", []):
        out += [f.get("dialetto"), f.get("italiano")]
    for t in v.get("traduzioni", []):
        out += [t.get("grafia"), t.get("nota")]
    return [x for x in out if x]


def _controlla_elenco(voci: list[dict], campi: dict, nome: str, d: Dati) -> None:
    visti: dict[str, str] = {}
    for v in voci:
        dove = f"{v.get('_file')} (voce «{v.get('lemma', '?')}»)"
        for campo, tipo in campi.items():
            if campo not in v:
                d.errori.append(f"{dove}: manca il campo «{campo}».")
            elif not isinstance(v[campo], tipo):
                d.errori.append(f"{dove}: il campo «{campo}» ha un tipo sbagliato.")
        ident = v.get("id")
        if isinstance(ident, str):
            if not RE_ID.match(ident) or ident != ident.lower():
                d.errori.append(f"{dove}: id «{ident}» non valido (solo minuscole, cifre e "
                                f"trattini, niente spazi).")
            if ident in visti:
                d.errori.append(f"{dove}: id «{ident}» già usato in {visti[ident]}.")
            visti[ident] = v.get("_file", "?")
        for s in _testi_di(v):
            if not _markup_ok(s):
                d.avvisi.append(f"{dove}: segni di corsivo «_» o di «e» muta «{{e}}» "
                                f"non bilanciati in: {s[:80]}")


def verifica(d: Dati) -> None:
    _controlla_elenco(d.voci, CAMPI_VOCE, "voci", d)
    _controlla_elenco(d.italiano, CAMPI_ITALIANO, "italiano", d)
    if d.errori:
        return
    ordina(d)
    d.per_id = {v["id"]: v for v in d.voci}
    for v in d.voci:
        d.per_chiave.setdefault(chiave(v["lemma"]), []).append(v)
    # rimandi verso voci inesistenti: avviso (nel sito restano senza link)
    mancanti = 0
    for v in d.voci:
        for r in v["rimandi"]:
            if chiave(r.get("voce", "")) not in d.per_chiave:
                mancanti += 1
    if mancanti:
        d.avvisi.append(f"{mancanti} rimandi puntano a parole che non sono a lemma: nel sito "
                        f"restano senza link (elenco in controlli/rapporto_voci_dialetto.md).")
    # collegamenti italiano → dialetto verso id inesistenti
    for v in d.italiano:
        for t in v["traduzioni"]:
            for i in t.get("id_voci", []):
                if i not in d.per_id:
                    d.avvisi.append(f"{v['_file']} (voce «{v['lemma']}»): la traduzione "
                                    f"«{t.get('grafia')}» punta alla voce «{i}», che non esiste.")
    for img in d.immagini:
        if not (DATI / "immagini" / img["file"]).exists():
            d.errori.append(f"dati/immagini.json: manca il file dati/immagini/{img['file']}.")
        for i in img.get("voci", []):
            if i not in d.per_id:
                d.avvisi.append(f"dati/immagini.json: l'immagine {img['file']} è collegata alla "
                                f"voce «{i}», che non esiste.")


def ordina(d: Dati) -> None:
    """Ordine alfabetico come nel libro: per chiave senza accenti e apostrofi, a parità per
    numero di omografo. Così una voce aggiunta a mano finisce al posto giusto."""
    d.voci.sort(key=lambda v: (lettera(v["lemma"]), chiave(v["lemma"]), v.get("omografo") or 0))
    d.italiano.sort(key=lambda v: (lettera(v["lemma"]), chiave(v["lemma"])))
