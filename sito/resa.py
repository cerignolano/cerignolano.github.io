"""Trasforma il markup dei dati (`_corsivo_`, `{e}`, `^2`) in HTML per il sito, con i
collegamenti tra le voci e le spiegazioni delle abbreviazioni.

Tutti gli indirizzi sono relativi: ogni funzione riceve `r`, il percorso che dalla pagina
corrente porta alla radice del sito (es. "../../"). Così il sito funziona sia sul computer
sia in una sottocartella di GitHub Pages.
"""

from __future__ import annotations

import html
import re
from collections import defaultdict
from urllib.parse import quote

from markupsafe import Markup

from dati import Dati, chiave, lettera

RE_CORSIVO = re.compile(r"_(.+?)_", re.S)

# Parole dopo le quali una parola in corsivo è un rimando a un'altra voce
# (es. «da _babbi{e}_», «anche: _sbiè_», «mod.: _ebbroj{e}_»). Le parole latine, francesi…
# sono precedute da «lat.», «fr.» e simili, quindi non diventano link.
RE_PRIMA_DI_LINK = re.compile(
    r"(?:\b(?:da|di|dal|dalla|dallo|dai|dagli)|anche:|mod\.:|arc\.:|vd\.|\bv\.|cfr\.)\s*$")

ETICHETTE_FRASI = {
    "espressione": None,
    "proverbio": "Proverbio",
    "cantilena": "Cantilena",
    "filastrocca": "Filastrocca",
    "giaculatoria": "Giaculatoria",
    "scioglilingua": "Scioglilingua",
    "indovinello": "Indovinello",
}


# --------------------------------------------------------------------------- indirizzi

def q(ident: str) -> str:
    return quote(ident, safe="-")


def u_voce(ident: str) -> str:
    return f"voce/{q(ident)}/"


def u_lettera(l: str) -> str:
    return f"dialetto/{l}/"


def u_lettera_ita(l: str) -> str:
    return f"italiano/{l}/"


def u_ita(v: dict) -> str:
    return f"italiano/{lettera(v['lemma'])}/#{q(v['id'])}"


def u_tema(ident: str) -> str:
    return f"argomenti/{q(ident)}/"


# --------------------------------------------------------------------------- testo

def semplice(s: str | None) -> str:
    """Testo senza markup, per la ricerca e i titoli delle pagine."""
    s = re.sub(r"\^\d+", "", s or "").replace("{e}", "e").replace("_", "")
    return re.sub(r"\s+", " ", s).strip()


def base_html(s: str) -> str:
    """Testo → HTML: escape, «e» muta, numeri in apice (senza corsivo)."""
    s = html.escape(s, quote=False)
    s = s.replace("{e}", '<span class="em">e</span>')
    return re.sub(r"\^(\d+)", r"<sup>\1</sup>", s)


class Resa:
    def __init__(self, d: Dati):
        self.d = d
        self.abbr = {re.sub(r"\s", "", a["sigla"]): a["significato"] for a in d.abbreviazioni}
        modelli = []
        for s in sorted(self.abbr, key=len, reverse=True):
            p = re.escape(s).replace(r"\.", r"\.\s?")
            modelli.append(p[:-3] if p.endswith(r"\s?") else p)
        self.re_abbr = re.compile(r"(?<![\w])(" + "|".join(modelli) + ")")

        # voci italiane per chiave (per i rimandi «v. …» della parte italiana)
        self.ita_per_chiave: dict[str, dict] = {}
        for v in d.italiano:
            self.ita_per_chiave.setdefault(chiave(v["lemma"]), v)

        # collegamenti inversi: da una voce dialettale alle voci italiane e ai riquadri
        self.da_italiano: dict[str, list[dict]] = defaultdict(list)
        for v in d.italiano:
            for t in v["traduzioni"]:
                for i in t.get("id_voci", []):
                    if v not in self.da_italiano[i]:
                        self.da_italiano[i].append(v)
        self.da_temi: dict[str, list[dict]] = defaultdict(list)
        for tema in d.temi:
            for g in tema["gruppi"]:
                for p in g["parole"]:
                    for i in p.get("id_voci", []):
                        if tema not in self.da_temi[i]:
                            self.da_temi[i].append(tema)
        self.immagini_di: dict[str, list[dict]] = defaultdict(list)
        for img in d.immagini:
            for i in img.get("voci", []):
                self.immagini_di[i].append(img)

    # ----------------------------------------------------------------- pezzi di testo

    def _romano(self, s: str, abbr: bool, senza: tuple[str, ...], focus: bool) -> str:
        s = html.escape(s, quote=False)
        if abbr:
            def sostituisci(m: re.Match) -> str:
                chiave_abbr = re.sub(r"\s", "", m.group(1))
                if chiave_abbr in senza or chiave_abbr not in self.abbr:
                    return m.group(1)
                spiegazione = html.escape(self.abbr[chiave_abbr])
                tab = ' tabindex="0"' if focus else ""
                return f'<abbr title="{spiegazione}"{tab}>{m.group(1)}</abbr>'
            s = self.re_abbr.sub(sostituisci, s)
        s = s.replace("{e}", '<span class="em">e</span>')
        return re.sub(r"\^(\d+)", r"<sup>\1</sup>", s)

    def testo(self, s: str | None, r: str = "", collega=None, abbr: bool = False,
              senza: tuple[str, ...] = (), focus: bool = False) -> Markup:
        """Markup → HTML. `collega(segmento, testo_prima)` restituisce l'id della voce a cui
        far puntare una parola in corsivo, oppure None."""
        if not s:
            return Markup("")
        out, pos = [], 0
        for m in RE_CORSIVO.finditer(s):
            romano = s[pos:m.start()]
            out.append(self._romano(romano, abbr, senza, focus))
            segmento = m.group(1)
            h = f"<i>{base_html(segmento)}</i>"
            if collega:
                ident = collega(segmento, romano)
                if ident:
                    h = f'<a href="{r}{u_voce(ident)}">{h}</a>'
            out.append(h)
            pos = m.end()
        out.append(self._romano(s[pos:], abbr, senza, focus))
        return Markup("".join(out))

    # ----------------------------------------------------------------- collegamenti

    def risolvi(self, grafia: str, escludi: str | None = None) -> str | None:
        """Id della voce indicata da una grafia (con l'eventuale numero di omografo)."""
        candidati = self.d.per_chiave.get(chiave(grafia), [])
        m = re.search(r"\^(\d+)", grafia)
        if m:
            for c in candidati:
                if c.get("omografo") == int(m.group(1)):
                    return c["id"] if c["id"] != escludi else None
        candidati = [c for c in candidati if c["id"] != escludi]
        return candidati[0]["id"] if candidati else None

    def collegatore(self, v: dict):
        ammessi = {chiave(x["voce"]) for x in v.get("rimandi", [])}
        if v.get("etimologia"):
            ammessi |= {chiave(x) for x in v["etimologia"].get("da_voci", [])}

        def collega(segmento: str, prima: str) -> str | None:
            k = chiave(segmento)
            if k not in self.d.per_chiave:
                return None
            if k not in ammessi and not RE_PRIMA_DI_LINK.search(prima):
                return None
            return self.risolvi(segmento, escludi=v["id"])
        return collega

    # ----------------------------------------------------------------- voce dialettale

    def voce(self, v: dict, r: str) -> dict:
        """Pezzi HTML di una voce dialetto → italiano."""
        collega = self.collegatore(v)
        rimandi_riga = []
        for tipo in ("vedi", "femminile", "plurale", "forma_di"):
            elenco = [x for x in v["rimandi"] if x["tipo"] == tipo]
            if not elenco or (tipo != "vedi" and v["significati"]):
                continue
            link = []
            for x in elenco:
                g = f"<i>{base_html(x.get('grafia') or x['voce'])}</i>"
                ident = self.risolvi(x.get("grafia") or x["voce"], escludi=v["id"])
                link.append(f'<a href="{r}{u_voce(ident)}">{g}</a>' if ident else g)
            prima = (self.testo("vd.", abbr=True, focus=True) if tipo == "vedi" else "di")
            rimandi_riga.append(Markup(f"{prima} {' e '.join(link)}"))
        frasi = []
        for f in v["fraseologia"]:
            frasi.append({
                "tipo": f["tipo"],
                "etichetta": ETICHETTE_FRASI.get(f["tipo"]),
                "dialetto": self.testo(f["dialetto"]),
                "italiano": self.testo(f.get("italiano")),
            })
        eti = v.get("etimologia")
        return {
            "grafia": Markup(base_html(v["grafia"])),
            "omografo": v.get("omografo"),
            "categoria": self.testo(v.get("categoria"), abbr=True, focus=True),
            "etimologia": self.testo(eti["testo"], r, collega, abbr=True, senza=("v.",),
                                     focus=True) if eti else None,
            "significati": [self.testo(s, r, collega) for s in v["significati"]],
            "rimandi": rimandi_riga,
            "frasi": frasi,
        }

    def breve(self, v: dict, lunghezza: int = 90) -> str:
        """Prima parte del significato, in testo semplice (elenchi e descrizioni)."""
        if v["significati"]:
            s = semplice("; ".join(v["significati"]))
        elif v["rimandi"]:
            etichetta = {"vedi": "vedi", "femminile": "femminile di", "plurale": "plurale di"}
            x = v["rimandi"][0]
            s = f"{etichetta.get(x['tipo'], 'vedi')} {semplice(x.get('grafia') or x['voce'])}"
        elif v["fraseologia"]:
            s = semplice(v["fraseologia"][0]["dialetto"])
        else:
            s = ""
        return s if len(s) <= lunghezza else s[: lunghezza - 1].rsplit(" ", 1)[0] + "…"

    # ----------------------------------------------------------------- parte italiana

    def parola(self, t: dict, r: str) -> Markup:
        """Una traduzione o una parola di un riquadro, con il link alla voce dialettale."""
        g = f"<i>{base_html(t['grafia'])}</i>"
        ids = t.get("id_voci", [])
        if len(ids) == 1:
            g = f'<a href="{r}{u_voce(ids[0])}">{g}</a>'
        elif ids:
            numeri = []
            for n, i in enumerate(ids, 1):
                num = self.d.per_id[i].get("omografo") or n if i in self.d.per_id else n
                numeri.append(f'<a class="omo" href="{r}{u_voce(i)}" '
                              f'aria-label="{html.escape(semplice(t["grafia"]))}, voce {num}">'
                              f'<sup>{num}</sup></a>')
            g += "".join(numeri)
        if t.get("nota"):
            g += f" ({self.testo(t['nota'], abbr=True)})"
        return Markup(g)

    def voce_italiana(self, v: dict, r: str) -> Markup:
        parti = []
        if v.get("nota"):
            parti.append(f'<span class="nota">({self.testo(v["nota"])})</span> ')
        parti.append(", ".join(self.parola(t, r) for t in v["traduzioni"]))
        for x in v.get("rimandi", []):
            dest = self.ita_per_chiave.get(chiave(x["voce"]))
            nome = html.escape(x["voce"])
            parti.append(f'v. <a href="{r}{u_ita(dest)}">{nome}</a>' if dest else f"v. {nome}")
        for f in v.get("fraseologia", []):
            parti.append(f'<span class="frase-ita">{self.testo(f.get("italiano"))}: '
                         f'{self.testo(f.get("dialetto"))}</span>')
        return Markup(" ".join(p for p in parti if p))
