"""Mostra il sito generato sul proprio computer, come lo vedranno i visitatori.

Uso (dopo `sito/genera.py`):
    .venv/Scripts/python sito/anteprima.py

Poi aprire http://localhost:8000 nel browser. Per fermarlo: Ctrl+C.
"""

import functools
import http.server
import sys
from pathlib import Path

PUBBLICO = Path(__file__).resolve().parent.parent / "pubblico"
PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 8000


def main() -> int:
    if not (PUBBLICO / "index.html").exists():
        print("Il sito non è ancora stato generato: lanciare prima sito/genera.py")
        return 1
    gestore = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(PUBBLICO))
    with http.server.ThreadingHTTPServer(("127.0.0.1", PORTA), gestore) as server:
        print(f"Anteprima su http://localhost:{PORTA}  (Ctrl+C per fermare)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
