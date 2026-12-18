"""Test del generatore del sito: resa del markup, abbreviazioni, collegamenti tra voci."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sito"))

from dati import carica, chiave  # noqa: E402
from resa import Resa, base_html, semplice  # noqa: E402


@pytest.fixture(scope="module")
def resa():
    d = carica()
    assert not d.errori, d.errori
    return Resa(d)


def test_markup_base():
    assert base_html("abbind{e}") == 'abbind<span class="em">e</span>'
    assert base_html("magghi{e}^2") == 'magghi<span class="em">e</span><sup>2</sup>'
    assert base_html("a<b") == "a&lt;b"
    assert semplice("_L’ucchie vol{e}_ ’u vinde^2") == "L’ucchie vole ’u vinde"


def test_chiave_ignora_accenti_e_apostrofi():
    assert chiave("’Ngappè") == chiave("ngappe") == "ngappe"
    assert chiave("magghi{e}^2") == "magghie"


def test_abbreviazioni_spiegate(resa):
    h = str(resa.testo("s.m. arc.", abbr=True))
    assert '<abbr title="sostantivo maschile">s.m.</abbr>' in h
    assert '<abbr title="arcaico">arc.</abbr>' in h
    # forma compatta senza spazio: «prep.art.» come «prep. art.»
    assert "<abbr" in str(resa.testo("prep.art.", abbr=True))


def test_rimandi_cliccabili(resa):
    v = resa.d.per_id["ùmene"]          # «ùmene pl. di goume e oume»
    h = resa.voce(v, "../../")
    riga = str(h["rimandi"][0])
    assert 'href="../../voce/goume/"' in riga and 'href="../../voce/oume/"' in riga


def test_etimologia_interna_cliccabile(resa):
    v = resa.d.per_id["abbetumoite"]    # «(da abbetumè)»
    h = resa.voce(v, "../../")
    assert 'href="../../voce/abbetum%C3%A8/"' in str(h["etimologia"])


def test_parole_straniere_non_diventano_link(resa):
    v = resa.d.per_id["abbinde"]        # «(lat. adventum)»
    assert "href" not in str(resa.voce(v, "")["etimologia"])


def test_omografo_numerato(resa):
    # «chiachiuppe² pl. di chiachioppe¹» deve puntare proprio all'omografo 1
    v = resa.d.per_id["chiachiuppe-2"]
    assert resa.risolvi("chiachiopp{e}^1", escludi=v["id"]) == "chiachioppe-1"
