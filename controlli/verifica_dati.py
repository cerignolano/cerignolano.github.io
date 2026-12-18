"""Controlla i dati in `dati/` dopo una modifica a mano.

Uso:
    .venv/Scripts/python controlli/verifica_dati.py

Stampa gli errori (da correggere: il sito non si genera finché ci sono) e gli avvisi
(da guardare, ma non bloccano).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sito"))

from dati import carica  # noqa: E402


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    d = carica()
    print(f"Voci dialetto → italiano: {len(d.voci)}")
    print(f"Voci italiano → dialetto: {len(d.italiano)}")
    print(f"Riquadri tematici: {len(d.temi)}")
    if d.avvisi:
        print(f"\nAvvisi ({len(d.avvisi)}):")
        for a in d.avvisi[:50]:
            print(f"  - {a}")
        if len(d.avvisi) > 50:
            print(f"  … e altri {len(d.avvisi) - 50}")
    if d.errori:
        print(f"\nERRORI ({len(d.errori)}), da correggere:")
        for e in d.errori:
            print(f"  - {e}")
        return 1
    print("\nNessun errore.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
