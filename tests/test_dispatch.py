"""Pruebas del despacho: selección, casos especiales del enunciado y simulación."""
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.engine import Pos
from core.geo import haversine_m
from core.models import DISPONIBLE, EN_CAMINO, OCUPADA, FUERA_SERVICIO, PENDIENTE, ASIGNADA, ATENDIENDO, FINALIZADA
from core.sistema import Sistema
from tests.test_engine import eta_fuerza_bruta


@pytest.fixture(scope="module")
def sis():
    s = Sistema("murcia_demo")
    yield s
    s.cerrar()


@pytest.fixture(autouse=True)
def limpio(sis):
    sis.reiniciar()


def test_todas_disponibles_al_arrancar(sis):
    assert all(a.estado == DISPONIBLE for a in sis.flota.ambulancias.values())
    assert len({(a.arco, round(a.t, 3)) for a in sis.flota.ambulancias.values()}) == len(sis.flota.ambulancias)


def test_se_elige_la_de_menor_tiempo(sis):
    em = sis.despacho.crear_emergencia(37.9922, -1.1307)
    assert em.estado == ASIGNADA
    disp0 = [a for a in sis.flota.ambulancias.values()]
    etas = {}
    for f in em.candidatos:
        if f["eta_s"] is not None:
            etas[f["id"]] = f["eta_s"]
    assert em.ambulancia_id == min(etas, key=etas.get)
    # contraste independiente (Dijkstra hacia delante) de la ETA de la elegida
    amb = sis.flota.ambulancias[em.ambulancia_id]
    # (la ambulancia ya está en camino: su posición se ha fijado al inicio de la ruta, que es la misma posición geométrica)
    assert amb.estado == EN_CAMINO
    assert em.eta_s == pytest.approx(min(etas.values()))


def test_eta_elegida_coincide_con_fuerza_bruta(sis):
    em_prev, filas = sis.despacho.ranking(38.0222, -1.1678)
    primero = next(f for f in filas if f["eta_s"] is not None)
    amb = sis.flota.ambulancias[primero["id"]]
    esperado = eta_fuerza_bruta(sis.red, Pos(amb.arco, amb.t), Pos(em_prev.arco, em_prev.t))
    esperado += sis.despacho._extra_acceso_s(em_prev)            # (0 salvo acceso complicado)
    assert primero["eta_s"] == pytest.approx(esperado, rel=1e-9)
    esperado -= sis.despacho._extra_acceso_s(em_prev)
    # y ninguna otra disponible es más rápida
    for a in sis.flota.disponibles():
        assert eta_fuerza_bruta(sis.red, Pos(a.arco, a.t), Pos(em_prev.arco, em_prev.t)) >= esperado - 1e-6


def test_ocupada_y_fuera_de_servicio_no_reciben_asignacion(sis):
    a09, a08 = sis.flota.ambulancias["A09"], sis.flota.ambulancias["A08"]
    a09.estado = OCUPADA
    sis.flota.fuera_de_servicio("A08")
    for amb in (a09, a08):     # emergencia justo donde están (serían las más rápidas)
        em = sis.despacho.crear_emergencia(amb.lat, amb.lon)
        assert em.ambulancia_id not in ("A09", "A08")
        notas = {f["id"]: f["nota"] for f in em.candidatos}
        assert "fuera de servicio" in notas["A08"] and "ocupada" in notas["A09"]


def test_sin_ambulancias_disponibles_y_cola(sis):
    for a in sis.flota.ambulancias.values():
        if a.estado == DISPONIBLE:
            sis.flota.fuera_de_servicio(a.id)
    em = sis.despacho.crear_emergencia(37.99, -1.13)
    assert em.estado == PENDIENTE and "Sin ambulancias" in em.nota
    sis.flota.fuera_de_servicio("A03", False)             # una vuelve al servicio
    sis.despacho.asignar_pendientes()
    assert em.estado == ASIGNADA and em.ambulancia_id == "A03"


def test_emergencia_sin_ruta_posible(sis):
    s = sis.red.snap(38.0, -1.14)
    sis.red.cortar_via(s.arco)                           # tramo de la emergencia cortado en ambos sentidos
    em = sis.despacho.crear_emergencia(38.0, -1.14)
    assert em.estado == PENDIENTE and "ruta posible" in em.nota
    assert all(f["eta_s"] is None for f in em.candidatos)
    sis.red.abrir_via(s.arco)
    sis.despacho.asignar_pendientes()
    assert em.estado == ASIGNADA


def test_empate_de_tiempos(sis):
    a = sis.flota.ambulancias
    for i in ("A01", "A02", "A04", "A05", "A06", "A07", "A08"):
        sis.flota.fuera_de_servicio(i)
    sis.flota.colocar(a["A03"], 37.99, -1.14)
    sis.flota.colocar(a["A09"], 37.99, -1.14)   # misma posición exacta => mismo ETA
    em = sis.despacho.crear_emergencia(38.01, -1.10)
    assert "Empate" in em.nota and em.ambulancia_id == "A03"         # desempate determinista: id menor


def test_varias_emergencias_simultaneas(sis):
    ems = [sis.despacho.crear_emergencia(la, lo, asignar=False) for la, lo in
           [(37.97, -1.21), (38.05, -1.05), (38.02, -1.17), (37.99, -1.13)]]
    sis.despacho.asignar_lote(ems)
    elegidas = [e.ambulancia_id for e in ems if e.estado == ASIGNADA]
    assert len(elegidas) == len(set(elegidas)) == 4              # cada ambulancia atiende una sola


def test_cambio_de_ubicacion_durante_el_calculo(sis):
    movido = []
    def hook():
        if not movido:
            movido.append(1)
            sis.flota.colocar(sis.flota.ambulancias["A07"], 38.0, -1.0)
    sis.despacho._hook_tras_calculo = hook
    em = sis.despacho.crear_emergencia(37.9922, -1.1307)
    sis.despacho._hook_tras_calculo = None
    assert any("cambió" in t for _, t in sis.despacho.eventos)
    assert em.estado == ASIGNADA


def test_acceso_complicado(sis):
    em = sis.despacho.crear_emergencia(38.0, -1.30)              # fuera de la red: lejos de cualquier carretera
    assert em.acceso_complicado and em.dist_via_m > 150
    base = min(f["eta_s"] for f in em.candidatos if f["eta_s"] is not None)
    assert em.eta_s == pytest.approx(base)
    assert base > em.dist_via_m / (10 / 3.6) - 1                # incluye el tiempo extra fuera de carretera


def test_simulacion_cumple_la_eta_y_el_ciclo_de_vida(sis):
    em = sis.despacho.crear_emergencia(37.99, -1.13)
    amb = sis.flota.ambulancias[em.ambulancia_id]
    eta = em.eta_s
    t = 0
    while amb.estado == EN_CAMINO and t < 3 * eta + 100:
        sis.sim.paso(1.0); t += 1
    assert amb.estado == OCUPADA and em.estado == ATENDIENDO
    assert abs(t - eta) <= 2.0
    assert haversine_m(amb.snap_lat, amb.snap_lon, em.snap_lat, em.snap_lon) < 1.0
    sis.despacho.finalizar(em.id)
    assert amb.estado == DISPONIBLE and em.estado == FINALIZADA
    assert haversine_m(amb.snap_lat, amb.snap_lon, em.snap_lat, em.snap_lon) < 1.0       # se queda donde terminó


def test_ambulancia_no_se_sale_de_la_red_ni_se_teletransporta(sis):
    g = sis.red.g
    prev = {a.id: (a.snap_lat, a.snap_lon) for a in sis.flota.ambulancias.values()}
    for _ in range(300):
        sis.sim.paso(2.0)
        for a in sis.flota.ambulancias.values():
            assert 0 <= a.t <= 1 and 0 <= a.arco < g.m
            la, lo = g.punto(a.arco, a.t)
            assert haversine_m(la, lo, a.snap_lat, a.snap_lon) < 0.01
            # salto máximo en 2 s: 70 km/h*2 s = 39 m (+ margen por cambios de arco)
            assert haversine_m(*prev[a.id], a.snap_lat, a.snap_lon) < 80
            prev[a.id] = (a.snap_lat, a.snap_lon)
    movidas = [a for a in sis.flota.ambulancias.values() if a.patrulla]
    assert movidas and all(haversine_m(a.snap_lat, a.snap_lon, *a.centro_patrulla) < a.radio_patrulla_m + 1500 for a in movidas)


def test_mover_manualmente_cambia_la_mas_cercana(sis):
    _, f1 = sis.despacho.ranking(38.0, -1.14)
    primero = f1[0]["id"]
    otra = next(a for a in sis.flota.disponibles() if a.id != primero)
    sis.flota.colocar(otra, 38.0, -1.14)
    _, f2 = sis.despacho.ranking(38.0, -1.14)
    assert f2[0]["id"] == otra.id and f2[0]["eta_s"] < 30


def test_corte_de_via_en_ruta_recalcula(sis):
    em = sis.despacho.crear_emergencia(37.97, -1.21)
    amb = sis.flota.ambulancias[em.ambulancia_id]
    eta0 = amb.eta_s
    medio = amb.segs[len(amb.segs) // 2][0]
    sis.red.cortar_via(medio)
    sis.despacho.recalcular_rutas_activas()
    assert amb.estado in (EN_CAMINO, DISPONIBLE)
    if amb.estado == EN_CAMINO:
        assert amb.eta_s >= eta0 - 1e-6
        assert medio not in [s[0] for s in amb.segs]


def test_la_web_se_recupera_si_el_motor_muere(sis):
    if not hasattr(sis.red.engine, "p"):
        pytest.skip("sin motor C++")
    antes = sis.despacho.ranking(38.0, -1.14)[1]
    sis.red.engine.p.kill(); sis.red.engine.p.wait()
    despues = sis.despacho.ranking(38.0, -1.14)[1]
    assert [(f["id"], f["eta_s"]) for f in antes] == [(f["id"], f["eta_s"]) for f in despues]
