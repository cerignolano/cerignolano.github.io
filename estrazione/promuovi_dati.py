"""Porta i dati estratti e verificati da `estrazione/output/` nella cartella definitiva `dati/`.

Da quel momento `dati/` è la FONTE DI VERITÀ: il proprietario la modifica a mano, e nessuno
script di estrazione deve più sovrascriverla. Per questo lo script si rifiuta di partire se
`dati/` esiste già.

Struttura prodotta:
    dati/voci/a.json … z.json        dialetto → italiano, un file per lettera iniziale
    dati/italiano/a.json … z.json    italiano → dialetto
    dati/temi.json                   riquadri tematici («parole per argomento»)
    dati/abbreviazioni.json          sigle del libro + sigle aggiunte (con la fonte)
    dati/poesia.json
    dati/immagini.json + dati/immagini/*.png
    dati/testi/*.md                  premessa, avvertenze, bibliografia, crediti

Uso (una volta sola):
    .venv/Scripts/python estrazione/promuovi_dati.py
"""

from __future__ import annotations

import json
import shutil
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
OUT = RADICE / "estrazione" / "output"
DATI = RADICE / "dati"

# Campi calcolati durante l'estrazione che non servono nei dati definitivi: si ricalcolano
# (rimandi non trovati) o valgono solo per la revisione iniziale (dubbi, nei rapporti).
CAMPI_DA_TOGLIERE = {"dubbi", "rimandi_non_trovati", "etimologie_non_trovate"}


def lettera(lemma: str) -> str:
    """Lettera iniziale per dividere i file: la prima lettera, senza accenti né apostrofi
    (’ngappè → n, àbele-àbele → a)."""
    s = unicodedata.normalize("NFD", lemma.lower())
    for c in s:
        if "a" <= c <= "z":
            return c
    return "altro"


def scrivi_json(percorso: Path, dati) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    percorso.write_text(json.dumps(dati, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def per_lettera(voci: list[dict], cartella: Path) -> dict[str, int]:
    gruppi: dict[str, list[dict]] = defaultdict(list)
    for v in voci:
        pulita = {k: x for k, x in v.items() if k not in CAMPI_DA_TOGLIERE}
        # il testo come stampato resta come riferimento, ma con un nome che ne dice l'uso
        if "testo_originale" in pulita:
            pulita["testo_libro"] = pulita.pop("testo_originale")
        gruppi[lettera(v["lemma"])].append(pulita)
    for l, elenco in gruppi.items():
        scrivi_json(cartella / f"{l}.json", elenco)
    return {l: len(e) for l, e in sorted(gruppi.items())}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if DATI.exists():
        print("La cartella dati/ esiste già: è la fonte di verità e non va sovrascritta.")
        print("Se serve rifare l'estrazione, confrontare i risultati con dati/ a mano.")
        return 1

    voci = json.loads((OUT / "voci_dialetto.json").read_text(encoding="utf-8"))
    italiano = json.loads((OUT / "voci_italiano.json").read_text(encoding="utf-8"))
    print("voci dialetto → italiano:", per_lettera(voci, DATI / "voci"))
    print("voci italiano → dialetto:", per_lettera(italiano, DATI / "italiano"))

    shutil.copy(OUT / "temi.json", DATI / "temi.json")

    libro = json.loads((OUT / "testi" / "abbreviazioni.json").read_text(encoding="utf-8"))
    aggiunte = json.loads((RADICE / "estrazione" / "abbreviazioni_aggiuntive.json")
                          .read_text(encoding="utf-8"))["abbreviazioni"]
    abbreviazioni = [{"sigla": a["sigla"], "significato": a["significato"], "fonte": "libro"}
                     for a in libro]
    abbreviazioni += [{"sigla": a["sigla"], "significato": a["significato"],
                       "fonte": "aggiunta", "da_verificare": a["da_verificare"]}
                      for a in aggiunte]
    scrivi_json(DATI / "abbreviazioni.json", abbreviazioni)

    shutil.copy(OUT / "testi" / "poesia.json", DATI / "poesia.json")
    shutil.copy(OUT / "testi" / "immagini.json", DATI / "immagini.json")
    shutil.copytree(OUT / "immagini", DATI / "immagini")
    (DATI / "testi").mkdir(parents=True)
    for nome in ("premessa.md", "avvertenze.md", "bibliografia.md", "crediti.md"):
        shutil.copy(OUT / "testi" / nome, DATI / "testi" / nome)

    print(f"abbreviazioni: {len(libro)} dal libro + {len(aggiunte)} aggiunte")
    print("Fatto: dati/ è ora la fonte di verità.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
