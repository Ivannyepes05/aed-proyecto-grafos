"""Separación de datasets: calles (grafo.graph) / región (region.json) / flotas (flotas/*.json)."""
import json
import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from core.sistema import DATOS, Sistema, listar_flotas


@pytest.fixture(scope="module")
def sis():
    s = Sistema("murcia_demo")
    yield s
    s.cerrar()


def test_region_no_contiene_ambulancias():
    r = json.load(open(os.path.join(DATOS, "murcia_demo", "region.json"), encoding="utf-8"))
    assert "ambulancias" not in r and r["zonas"] and "bases" not in r and "hospitales" not in r


def test_hay_varias_flotas_sobre_la_misma_region():
    assert {"estandar", "reducida"} <= set(listar_flotas("murcia_demo"))


def test_cambiar_flota_no_recarga_la_red(sis):
    red = sis.red
    sis.cambiar_flota("estandar"); n_est = len(sis.flota.ambulancias)
    sis.cambiar_flota("reducida"); n_red = len(sis.flota.ambulancias)
    assert n_red < n_est and sis.red is red and sis.flota_id == "reducida"
    sis.cambiar_flota("estandar")


@pytest.mark.parametrize("flota", ["estandar", "reducida"])
def test_todas_las_flotas_son_coherentes(sis, flota):
    sis.cambiar_flota(flota)
    ids = [a.id for a in sis.flota.ambulancias.values()]
    assert len(ids) == len(set(ids))
    assert all(a.estado == "disponible" for a in sis.flota.ambulancias.values())
    sis.cambiar_flota("estandar")
