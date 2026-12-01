"""El programa de experimentos (C++) debe ser correcto (E1: los 3 algoritmos coinciden) y reproducible."""
import csv
import os
import subprocess
import sys
import tempfile

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)


@pytest.fixture(scope="module")
def binario():
    subprocess.run(["make", "-C", os.path.join(RAIZ, "engine"), "experimentos"], check=True, capture_output=True)
    return os.path.join(RAIZ, "engine", "experimentos")


def ejecutar(binario, carpeta, semilla=1):
    bases = os.path.join(carpeta, "bases.txt")
    subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "exportar_bases.py"), "murcia_demo", bases], check=True, capture_output=True)
    grafo = os.path.join(RAIZ, "data", "murcia_demo", "grafo.graph")
    subprocess.run([binario, grafo, bases, "60", str(semilla), carpeta], check=True, capture_output=True)


def leer(carpeta, nombre):
    with open(os.path.join(carpeta, nombre), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_e1_los_tres_algoritmos_coinciden(binario):
    with tempfile.TemporaryDirectory() as d:
        ejecutar(binario, d)
        for r in leer(d, "e1_algoritmos.csv"):
            assert float(r["max_dif_s"]) < 1e-6
            assert float(r["nodos_k_astar"]) < float(r["nodos_k_dijkstra"])      # A* expande menos nodos


def test_resultados_reproducibles(binario):
    with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
        ejecutar(binario, d1); ejecutar(binario, d2)
        for f in ("e2_politicas.csv", "e3_flota.csv", "e4_cortes.csv"):
            assert open(os.path.join(d1, f)).read() == open(os.path.join(d2, f)).read()


def test_distinta_semilla_distintos_resultados(binario):
    with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
        ejecutar(binario, d1, 1); ejecutar(binario, d2, 2)
        assert open(os.path.join(d1, "e3_flota.csv")).read() != open(os.path.join(d2, "e3_flota.csv")).read()


def test_flota_mayor_responde_antes(binario):
    with tempfile.TemporaryDirectory() as d:
        ejecutar(binario, d)
        medias = [float(r["media_min"]) for r in leer(d, "e3_flota.csv")]
        assert medias[0] > medias[-1]
