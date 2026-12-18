"""Test della scomposizione delle voci, con esempi reali presi dal libro.

Uso:
    .venv/Scripts/python -m pytest controlli
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "estrazione"))

from analizza_voci import Car, analizza_voce  # noqa: E402


def voce(*parti: tuple[str, str]) -> dict:
    """Costruisce una voce da coppie (stile, testo). Nel testo «{e}» indica una «e» muta
    e «^2» un apice, come nel markup prodotto dall'estrazione."""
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
    return analizza_voce(car, pagina=1)


def test_voce_semplice_con_etimologia_interna():
    v = voce(("b", "abb{e}tumoit{e}"), ("i", " agg."), ("r", " (da"), ("i", " abb{e}tumè"),
             ("r", ") Asfaltato"), ("i", "."))
    assert v["lemma"] == "abbetumoite"
    assert v["grafia"] == "abb{e}tumoit{e}"
    assert v["categoria"] == "agg."
    assert v["etimologia"] == {"testo": "da _abb{e}tumè_", "da_voci": ["abbetumè"]}
    assert v["significati"] == ["Asfaltato"]
    assert v["dubbi"] == []


def test_significati_multipli_e_proverbio():
    v = voce(("b", "abbind{e} "), ("i", "s.m."), ("r", " (lat. "), ("i", "adventum"),
             ("r", ") Riposo || "), ("i", "prov.: L’ucchi{e} vol{e} ’u vind{e} e la gamm{e} "
                                         "vol{e} l’abbind{e}."))
    assert v["categoria"] == "s.m."
    assert v["etimologia"]["testo"] == "lat. _adventum_"
    assert v["etimologia"]["da_voci"] == []
    assert v["significati"] == ["Riposo"]
    assert v["fraseologia"] == [{
        "tipo": "proverbio",
        "dialetto": "_L’ucchi{e} vol{e} ’u vind{e} e la gamm{e} vol{e} l’abbind{e}_",
        "italiano": None,
    }]


def test_espressioni_con_spiegazione():
    v = voce(("b", "à"), ("i", " v."), ("r", " Devi; Hai; Sei || "), ("i", "À scij{e}:"),
             ("r", " devi andare; "), ("i", "À fatt{e}:"), ("r", " hai fatto."))
    assert v["significati"] == ["Devi", "Hai", "Sei"]
    assert v["fraseologia"] == [
        {"tipo": "espressione", "dialetto": "_À scij{e}_", "italiano": "devi andare"},
        {"tipo": "espressione", "dialetto": "_À fatt{e}_", "italiano": "hai fatto"},
    ]


def test_proverbio_con_due_punti_interni_resta_intero():
    v = voce(("b", "accogghi{e}"), ("i", " v."), ("r", " Raccogliere || "),
             ("i", "prov.: L’art{e} gaj{e} giard{e}in{e}: s{e} non accugghi{e} la s{e}r{e}, "
                   "accugghi{e} la mat{e}in{e}."))
    (frase,) = v["fraseologia"]
    assert frase["tipo"] == "proverbio"
    assert frase["italiano"] is None
    assert "giard{e}in{e}: s{e} non" in frase["dialetto"]


def test_rimando_vd():
    v = voce(("b", "abballatour{e}"), ("r", " vd. "), ("i", "ballatour{e}"), ("r", "."))
    assert v["categoria"] is None
    assert v["rimandi"] == [{"tipo": "vedi", "voce": "ballatoure", "grafia": "ballatour{e}"}]
    assert v["dubbi"] == []


def test_v_in_tondo_e_rimando_in_corsivo_e_verbo():
    rimando = voce(("b", "fàbbr{e}ch{e}"), ("r", " v. "), ("i", "fràbb{e}ch{e}"), ("r", "."))
    assert rimando["rimandi"][0]["tipo"] == "vedi"
    verbo = voce(("b", "abbafè"), ("i", " v."), ("r", " (lat. "), ("i", "bafa"),
                 ("r", ") Stancarsi."))
    assert verbo["categoria"] == "v."
    assert verbo["rimandi"] == []


def test_femminile_di():
    v = voce(("b", "abbraj{e}"), ("i", " f."), ("r", " di "), ("i", "abbroj{e}."))
    assert v["categoria"] == "f."
    assert v["rimandi"] == [{"tipo": "femminile", "voce": "abbroje", "grafia": "abbroj{e}"}]
    assert v["dubbi"] == []


def test_omografo_numerato():
    v = voce(("b", "magghi{e}^3"), ("i", " s.f."), ("r", " (fr. "), ("i", "maille"),
             ("r", ") Moneta, denaro."))
    assert v["lemma"] == "magghie"
    assert v["omografo"] == 3
    assert v["grafia"] == "magghi{e}"


def test_variante_tra_parentesi_diventa_rimando():
    v = voce(("b", "abbiè"), ("i", " v."), ("r", " (lat. "), ("i", "ad viam"),
             ("r", ") Avviare, avviarsi (anche: "), ("i", "sbiè"), ("r", ")."))
    assert v["significati"] == ["Avviare, avviarsi (anche: _sbiè_)"]
    assert v["rimandi"] == [{"tipo": "variante", "voce": "sbiè", "grafia": "sbiè"}]


def test_categoria_composta():
    v = voce(("b", "ca"), ("i", " cong."), ("r", " e "), ("i", "pron."), ("r", " (lat. "),
             ("i", "quia"), ("r", ") Che, ché, perché."))
    assert v["categoria"] == "cong. e pron."
    assert v["significati"] == ["Che, ché, perché"]


def test_parentesi_non_chiusa_non_blocca_la_fraseologia():
    v = voce(("b", "taveliè"), ("i", " v."), ("r", " Pranzare fra amici (il verbo viene usato "
                                                   "solo all’infinito || "),
             ("i", "T{e} pioic{e} a tav{e}liè!"))
    assert v["significati"] == ["Pranzare fra amici (il verbo viene usato solo all’infinito"]
    assert v["fraseologia"][0]["dialetto"] == "_T{e} pioic{e} a tav{e}liè!_"
    assert "parentesi non bilanciate" in v["dubbi"]


def test_v_in_tondo_seguito_da_definizione_e_verbo():
    # refuso del libro: «v.» in tondo, ma la voce ha etimologia e significati
    v = voce(("b", "cazziè"), ("r", " v. (da "), ("i", "cazz{e}"),
             ("r", ") Rimproverare aspramente."))
    assert v["rimandi"] == []
    assert v["significati"] == ["Rimproverare aspramente"]


def test_femminile_di_seguito_da_etimologia_e_significato():
    v = voce(("b", "sest{e}"), ("i", " f."), ("r", " di "), ("i", "sist{e}"), ("r", " (lat. "),
             ("i", "sextam"), ("r", ") Sesta."))
    assert v["rimandi"] == [{"tipo": "femminile", "voce": "siste", "grafia": "sist{e}"}]
    assert v["etimologia"]["testo"] == "lat. _sextam_"
    assert v["significati"] == ["Sesta"]
