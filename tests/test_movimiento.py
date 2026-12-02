"""Rondas de ambulancias y avance del reloj de simulación (escenario España demo)."""
import math

from core.geo import haversine_m
from core.models import DISPONIBLE, EN_CAMINO, OCUPADA
from core.movimiento import Ronda
from core.sistema import Sistema


def _sis():
    return Sistema("espana_demo", forzar_python=True)


def test_ronda_vaiven_y_longitud():
    s = _sis()
    r = Ronda(s.red.g, [[40.4168, -3.7038], [41.6488, -0.8891]], 90.0)   # Madrid - Zaragoza
    assert 270e3 < r.total < 330e3                                       # la red tiene tramos curvos
    a, b = r.punto(0.0), r.punto(r.total)
    assert haversine_m(*a, 40.4168, -3.7038) < 3000 and haversine_m(*b, 41.6488, -0.8891) < 3000
    assert r.punto(r.total + 10_000) == r.punto(r.total - 10_000)        # rebota al llegar al final
    assert r.punto(2 * r.total) == r.punto(0.0)                          # periodo: ida y vuelta


def test_rondas_son_circuitos_cerrados_sin_repetir_carretera():
    s = _sis()
    assert len(s.rondas) >= 12
    for ident, r in s.rondas.items():
        assert r.circular
        assert haversine_m(*r.punto(0.0), *r.punto(r.total)) < 1.0, ident               # el circuito se cierra
        assert r.punto(r.total + 5000) == r.punto(5000)                                  # y se repite
        tramos = [frozenset(((round(a[0], 5), round(a[1], 5)), (round(b[0], 5), round(b[1], 5))))
                  for a, b in zip(r.pts, r.pts[1:])]
        assert len(set(tramos)) / len(tramos) > 0.95, f"{ident} repite carretera"       # no hace ida y vuelta por lo mismo
        assert r.v * 3.6 <= 60                                                          # ronda tranquila, no velocidad de emergencia


def test_rondas_circulan_solo_por_la_red():
    s = _sis()
    assert len(s.rondas) >= 10
    for ident, r in s.rondas.items():
        for t in (0, 1800, 9000, 40000):
            la, lo = r.posicion(t)
            assert s.red.snap(la, lo).dist_m < 1.0, (ident, t)


def test_avanzar_mueve_las_rondas_y_llegan_las_emergencias():
    s = _sis()
    s.avanzar(1000.0, 300)
    antes = {i: (a.snap_lat, a.snap_lon) for i, a in s.flota.ambulancias.items()}
    s.avanzar(1010.0, 300)                                               # 10 s reales x300 = 50 min de modelo
    assert abs(s.sim.reloj_s - 3000.0) < 1e-6
    moviles = [i for i in s.rondas if (s.flota.ambulancias[i].snap_lat, s.flota.ambulancias[i].snap_lon) != antes[i]]
    assert len(moviles) == len(s.rondas)
    assert all(s.flota.ambulancias[i].snap_lat == antes[i][0] for i in ("A01", "A04"))   # las fijas no se mueven
    em = s.despacho.crear_emergencia(40.0, -3.0)
    amb = s.flota.ambulancias[em.ambulancia_id]
    assert amb.estado == EN_CAMINO and amb.eta_s > 0
    s.avanzar(1010.5, 300)
    assert amb.id not in s.rondas                                         # al atender una emergencia deja su ronda
    s.avanzar(1011.0, 900)                                               # el factor vigente es el anterior (300)
    s.avanzar(1011.0 + amb.eta_s / 900 + 5, 900)                         # tiempo de sobra: debe haber llegado
    assert amb.estado == OCUPADA
    assert math.isclose(amb.snap_lat, em.snap_lat, abs_tol=1e-6)
    s.despacho.finalizar(em.id)
    pos = (amb.snap_lat, amb.snap_lon)
    s.avanzar(1500.0, 300); s.avanzar(1600.0, 300)
    assert (amb.snap_lat, amb.snap_lon) == pos and amb.estado == DISPONIBLE   # se queda donde terminó, no salta


def test_pausa_no_avanza_el_reloj():
    s = _sis()
    s.avanzar(5.0, 0)
    s.avanzar(500.0, 0)
    assert s.sim.reloj_s == 0.0
    assert all(a.estado == DISPONIBLE for a in s.flota.ambulancias.values())
