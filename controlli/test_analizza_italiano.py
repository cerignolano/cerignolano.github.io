"""Test della sezione italiano → dialetto e dei riquadri, con esempi reali presi dal libro.

Uso:
    .venv/Scripts/python -m pytest controlli
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "estrazione"))

from analizza_italiano import analizza_riquadri, analizza_voce, dividi_in_voci  # noqa: E402
from analizza_voci import Car  # noqa: E402


def caratteri(*parti: tuple[str, str]) -> list[Car]:
    """Coppie (stile, testo); nel testo «{e}» = «e» muta, «^2» = apice."""
    car: list[Car] = []
    for stile, testo in parti:
        k = 0
        while k < len(testo):
            if testo.startswith("{e}", k):
                car.append(Car("e", stile, "e_muta"))
                k += 3
            elif testo[k] == "^":
                car.append(Car(testo[k + 1], stile, "apice"))
                k += 2
            else:
                car.append(Car(testo[k], stile, "testo"))
                k += 1
    return car


def voce(*parti):
    return analizza_voce(caratteri(*parti), pagina=1)


def riga(pagina, x, *parti) -> dict:
    """Una riga come la scrive estrai_grezzo.py."""
    pezzi = []
    for c in caratteri(*parti):
        pezzi.append({"testo": c.c, "stile": c.stile, "tipo": c.tipo})
    return {"pagina": pagina, "x": x, "testo": "".join(p["testo"] for p in pezzi),
            "pezzi": pezzi}


def test_piu_traduzioni():
    v = voce(("b", "abbassare "), ("i", "Avascè, calè"), ("r", "."))
    assert v["lemma"] == "abbassare"
    assert [t["grafia"] for t in v["traduzioni"]] == ["Avascè", "calè"]
    assert v["dubbi"] == []


def test_nota_prima_della_traduzione():
    v = voce(("b", "aborto "), ("r", "(di bovini e ovini) "), ("i", "Frascè"), ("r", "."))
    assert v["nota"] == "di bovini e ovini"
    assert v["traduzioni"][0]["grafia"] == "Frascè"


def test_parentesi_aperta_in_grassetto():
    v = voce(("b", "acido ("), ("r", "di ricotta) "), ("i", "Skand{e}."))
    assert v["lemma"] == "acido"
    assert v["nota"] == "di ricotta"
    assert v["traduzioni"][0]["grafia"] == "Skand{e}"
    assert v["dubbi"] == []


def test_femminile_dopo_la_traduzione():
    v = voce(("b", "abitudinario "), ("i", "Renzajoul{e}"), ("r", " (f.: "),
             ("i", "renzajol{e}"), ("r", ")."))
    (tr,) = v["traduzioni"]
    assert tr["nota"] == "f.: _renzajol{e}_"
    assert tr["forme"] == [{"tipo": "femminile", "grafia": "renzajol{e}", "voce": "renzajole"}]


def test_nota_dopo_una_virgola_va_alla_traduzione_precedente():
    v = voce(("b", "amante "), ("i", "Mand{e}nout{e}, cumboir{e},"), ("r", " (f.: "),
             ("i", "cummair{e}"), ("r", ")."))
    assert [t["grafia"] for t in v["traduzioni"]] == ["Mand{e}nout{e}", "cumboir{e}"]
    assert v["traduzioni"][1]["nota"] == "f.: _cummair{e}_"


def test_note_d_uso():
    v = voce(("b", "automobile "), ("i", "Bobbò"), ("r", " (inf.), "),
             ("i", "màch{e}n{e}, tomòbb{e}l{e}"), ("r", "."))
    assert [(t["grafia"], t["nota"]) for t in v["traduzioni"]] == [
        ("Bobbò", "inf."), ("màch{e}n{e}", None), ("tomòbb{e}l{e}", None)]


def test_rimando():
    v = voce(("b", "acciabattare"), ("r", " v. abborracciare."))
    assert v["traduzioni"] == []
    assert v["rimandi"] == [{"tipo": "vedi", "voce": "abborracciare"}]


def test_modo_di_dire_dopo_doppia_barra():
    v = voce(("b", "bocca "), ("i", "Vocch{e}"), ("r", " || In bocca: "), ("i", "’mmocch{e}"),
             ("r", "."))
    assert v["fraseologia"] == [{"italiano": "In bocca", "dialetto": "_’mmocch{e}_"}]


def test_lemma_su_due_righe():
    righe = [
        riga(263, 48, ("b", "addormentato (specialmente di animali ")),
        riga(263, 48, ("b", "domestici) "), ("i", "Ammasunoit{e}"), ("r", ".")),
        riga(263, 48, ("b", "affabile "), ("i", "Alla mano"), ("r", ".")),
    ]
    voci = [analizza_voce(car, p) for p, car in dividi_in_voci(righe)]
    assert [v["lemma"] for v in voci] == [
        "addormentato (specialmente di animali domestici)", "affabile"]


def test_riquadro_con_gruppi_e_varianti():
    righe = [
        riga(262, 206, ("sc", "abbigliamento")),
        riga(262, 52, ("sc", "copricapo: "), ("i", "bartoin{e}, catubb{e}"), ("r", " (o: "),
             ("i", "tubb{e}"), ("r", "), "), ("i", "c{e}bbuss{e},")),
        riga(262, 52, ("i", "tubb{e}.")),
        riga(262, 52, ("sc", "tessuti: "), ("i", "àlp{e}ch{e}."))
    ]
    (tema,) = analizza_riquadri(righe)
    assert tema["titolo"] == "abbigliamento"
    assert [g["titolo"] for g in tema["gruppi"]] == ["copricapo", "tessuti"]
    parole = tema["gruppi"][0]["parole"]
    assert [p["grafia"] for p in parole] == ["bartoin{e}", "catubb{e}", "c{e}bbuss{e}", "tubb{e}"]
    assert parole[1]["forme"] == [{"tipo": "variante", "grafia": "tubb{e}", "voce": "tubbe"}]
