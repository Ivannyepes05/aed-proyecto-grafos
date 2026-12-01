"""Verifica el motor: C++ == Python == Dijkstra hacia delante desde cada ambulancia (fuerza bruta independiente)."""
import heapq
import math
import os
import random
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.engine import Pos
from core.red import Red

GRAFO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "murcia_demo", "grafo.graph")


@pytest.fixture(scope="module")
def redes():
    py, cpp = Red(GRAFO, forzar_python=True), Red(GRAFO)
    assert "C++" in cpp.motor, "no se pudo usar el motor C++ (¿g++ instalado?)"
    yield py, cpp
    py.cerrar(); cpp.cerrar()


def eta_fuerza_bruta(red, src: Pos, dst: Pos):
    """Dijkstra HACIA DELANTE desde la posición de la ambulancia (implementación independiente del motor)."""
    g = red.g
    w = [red.peso(a) for a in range(g.m)]
    dist = {}
    pq = []

    def push(x, d):
        if d < dist.get(x, math.inf):
            dist[x] = d; heapq.heappush(pq, (d, x))
    b, rb = src.arco, g.rev[src.arco]
    if w[b] < math.inf: push(g.av[b], (1 - src.t) * w[b])
    if rb >= 0 and w[rb] < math.inf: push(g.au[b], src.t * w[rb])
    while pq:
        d, x = heapq.heappop(pq)
        if d > dist[x]: continue
        for a in g.out[x]:
            if w[a] < math.inf: push(g.av[a], d + w[a])
    ta, r = dst.arco, g.rev[dst.arco]
    best = math.inf
    if w[ta] < math.inf and g.au[ta] in dist: best = dist[g.au[ta]] + dst.t * w[ta]
    if r >= 0 and w[r] < math.inf and g.av[ta] in dist: best = min(best, dist[g.av[ta]] + (1 - dst.t) * w[r])
    pos_s = [(b, src.t)] + ([(rb, 1 - src.t)] if rb >= 0 else [])
    pos_d = [(ta, dst.t)] + ([(r, 1 - dst.t)] if r >= 0 else [])
    for sa, st in pos_s:
        for da, dt in pos_d:
            if sa == da and st <= dt + 1e-12 and w[sa] < math.inf:
                best = min(best, (dt - st) * w[sa])
    return best


def test_snap_igual_en_ambos_motores(redes):
    py, cpp = redes
    rng = random.Random(1)
    for _ in range(50):
        la, lo = rng.uniform(37.90, 38.10), rng.uniform(-1.29, -0.98)
        a, b = py.snap(la, lo), cpp.snap(la, lo)
        assert abs(a.dist_m - b.dist_m) < 0.05
        assert abs(a.lat - b.lat) < 1e-6 and abs(a.lon - b.lon) < 1e-6


def test_eta_cpp_python_y_fuerza_bruta(redes):
    py, cpp = redes
    g = py.g
    rng = random.Random(2)
    for _ in range(40):
        dst = Pos(rng.randrange(g.m), rng.random())
        fuentes = [(i, Pos(rng.randrange(g.m), rng.random())) for i in range(8)]
        r_py, r_cpp = py.route(dst, fuentes), cpp.route(dst, fuentes)
        for i, p in fuentes:
            esperado = eta_fuerza_bruta(py, p, dst)
            assert r_py[i].eta_s == pytest.approx(esperado, rel=1e-9, abs=1e-6)
            assert r_cpp[i].eta_s == pytest.approx(esperado, rel=1e-9, abs=1e-6)


def test_mismo_tramo_sin_pasar_por_vertices(redes):
    py, cpp = redes
    for red in (py, cpp):
        a = 100
        r = red.route(Pos(a, 0.9), [("x", Pos(a, 0.1))])["x"]
        assert r.directo >= 0 and not r.arcos
        assert r.eta_s == pytest.approx(0.8 * red.peso(a) if r.directo == a else 0.8 * red.peso(r.directo))


def test_cortes_de_via_y_factores(redes):
    py, cpp = redes
    g = py.g
    dst = Pos(500, 0.5)
    src = [("a", Pos(3000, 0.3))]
    for red in (py, cpp):
        base = red.route(dst, src)["a"].eta_s
        red.set_factores([2.0] * 6)
        assert red.route(dst, src)["a"].eta_s == pytest.approx(2 * base, rel=1e-6)
        red.set_factores([1.0] * 6)
        red.cortar_via(500)
        assert not red.route(dst, src)["a"].alcanzable        # destino aislado
        red.abrir_via(500)
        assert red.route(dst, src)["a"].eta_s == pytest.approx(base, rel=1e-6)
