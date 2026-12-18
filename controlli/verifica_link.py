"""Controlla che tutti i collegamenti interni del sito generato portino a una pagina esistente.

Uso (dopo `sito/genera.py`):
    .venv/Scripts/python controlli/verifica_link.py
"""

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

PUBBLICO = Path(__file__).resolve().parent.parent / "pubblico"
RE_LINK = re.compile(r'(?:href|src)="([^"]+)"')
RE_ID = re.compile(r'\sid="([^"]+)"')


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    pagine = list(PUBBLICO.rglob("*.html"))
    ancore: dict[Path, set[str]] = {}
    rotti: list[str] = []
    controllati = 0
    for pagina in pagine:
        testo = pagina.read_text(encoding="utf-8")
        rel = pagina.relative_to(PUBBLICO).as_posix()
        base = "http://sito/" + rel
        for link in RE_LINK.findall(testo):
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            url = urlparse(urljoin(base, link))
            percorso = PUBBLICO / unquote(url.path.lstrip("/"))
            if url.path.endswith("/"):
                percorso = percorso / "index.html"
            controllati += 1
            if not percorso.exists():
                rotti.append(f"{rel}: {link}")
                continue
            if url.fragment and percorso.suffix == ".html":
                if percorso not in ancore:
                    ancore[percorso] = set(RE_ID.findall(percorso.read_text(encoding="utf-8")))
                if unquote(url.fragment) not in ancore[percorso]:
                    rotti.append(f"{rel}: {link} (manca l'ancora)")
    print(f"Pagine: {len(pagine)}, collegamenti interni controllati: {controllati}")
    if rotti:
        print(f"Collegamenti rotti: {len(rotti)}")
        for r in rotti[:40]:
            print(f"  - {r}")
        return 1
    print("Nessun collegamento rotto.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
