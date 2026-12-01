"""Simulación del movimiento de las ambulancias por la red viaria.

Las ambulancias solo se mueven por arcos del grafo (nunca en línea recta entre dos puntos cualquiera),
así que no pueden atravesar edificios ni saltar a zonas sin conexión viaria.
 - EN CAMINO: siguen la ruta calculada con Dijkstra, a la velocidad del modelo de tiempos (la ETA se cumple).
 - DISPONIBLE con patrulla: paseo aleatorio por los arcos salientes, dentro de un radio alrededor de su centro.
"""
import math
import random

from .geo import haversine_m
from .models import DISPONIBLE, EN_CAMINO


class Simulacion:
    def __init__(self, red, flota, despacho, semilla=7):
        self.red, self.flota, self.despacho = red, flota, despacho
        self.rng = random.Random(semilla)
        self.reloj_s = 0.0
        self.activa = False

    # --------------------------------------------------------------- patrulla
    def iniciar_patrulla(self, amb_id, radio_m=3000.0):
        a = self.flota.ambulancias[amb_id]
        a.patrulla, a.radio_patrulla_m, a.centro_patrulla = True, radio_m, (a.snap_lat, a.snap_lon)

    def detener_patrulla(self, amb_id):
        self.flota.ambulancias[amb_id].patrulla = False

    def _siguiente_arco(self, a):
        g = self.red.g
        nodo, previo = g.av[a.arco], g.au[a.arco]
        opciones = [x for x in g.out[nodo] if x not in self.red.bloqueado]
        if not opciones:
            return None
        sin_vuelta = [x for x in opciones if g.av[x] != previo]
        opciones = sin_vuelta or opciones
        cla, clo = a.centro_patrulla
        if haversine_m(g.lat[nodo], g.lon[nodo], cla, clo) > a.radio_patrulla_m:      # volver hacia el centro
            return min(opciones, key=lambda x: haversine_m(g.lat[g.av[x]], g.lon[g.av[x]], cla, clo))
        return self.rng.choice(opciones)

    def _tiempo_patrulla(self, a, arco):
        g = self.red.g
        return max(self.red.peso(arco), g.length[arco] / (a.vel_kmh / 3.6))

    # --------------------------------------------------------------- paso de simulación
    def paso(self, dt_s):
        """Avanza dt_s segundos simulados todas las ambulancias."""
        self.reloj_s += dt_s
        self.despacho.reloj_s = self.reloj_s
        for a in list(self.flota.ambulancias.values()):
            if a.estado == EN_CAMINO:
                self._avanzar_ruta(a, dt_s)
            elif a.estado == DISPONIBLE and a.patrulla:
                self._avanzar_patrulla(a, dt_s)

    def _avanzar_ruta(self, a, dt):
        g = self.red.g
        while dt > 1e-9 and a.estado == EN_CAMINO:
            if a.seg_i >= len(a.segs):
                self._llegar(a); return
            arco, t0, t1 = a.segs[a.seg_i]
            w = self.red.peso(arco)
            if w == math.inf:                           # una vía de la ruta se ha cortado
                self.despacho.log(f"🚧 {a.id}: vía cortada en su ruta")
                self.despacho.recalcular_ruta(a)
                return
            restante = abs(t1 - a.t) * w
            if dt >= restante:
                dt -= restante
                self.flota.mover_a_posicion(a, arco, t1)
                a.seg_i += 1
                if a.seg_i < len(a.segs):
                    na, nt0, _ = a.segs[a.seg_i]
                    a.arco, a.t = na, nt0
                else:
                    self._llegar(a); return
            else:
                self.flota.mover_a_posicion(a, arco, a.t + (dt / w) * (1 if t1 >= a.t else -1))
                dt = 0
        if a.eta_s is not None:
            a.eta_s = max(0.0, self._eta_restante(a))

    def _eta_restante(self, a):
        total = 0.0
        for i in range(a.seg_i, len(a.segs)):
            arco, t0, t1 = a.segs[i]
            desde = a.t if i == a.seg_i else t0
            total += abs(t1 - desde) * self.red.peso(arco)
        return total

    def _llegar(self, a):
        em = self.despacho.emergencias[a.emergencia_id]
        self.flota.mover_a_posicion(a, em.arco, em.t)
        self.despacho.llegada(a)

    def _avanzar_patrulla(self, a, dt):
        g = self.red.g
        while dt > 1e-9:
            if a.arco in self.red.bloqueado:            # la ambulancia está sobre una vía cortada: sale en sentido contrario
                r = g.rev[a.arco]
                if r < 0 or r in self.red.bloqueado:
                    return
                self.flota.mover_a_posicion(a, r, 1 - a.t)
            w = self._tiempo_patrulla(a, a.arco)
            restante = (1 - a.t) * w
            if dt < restante:
                self.flota.mover_a_posicion(a, a.arco, a.t + dt / w)
                return
            dt -= restante
            nxt = self._siguiente_arco(a)
            if nxt is None:
                self.flota.mover_a_posicion(a, a.arco, 1.0); return
            self.flota.mover_a_posicion(a, nxt, 0.0)
