"""Rondas de las ambulancias disponibles que circulan por la red viaria.

Una ronda es un recorrido por varios puntos, calculado con Dijkstra sobre la propia red (la ambulancia solo circula
por arcos del grafo). Puede ser CIRCULAR (vuelve al primer punto y repite el circuito) o de vaivén (ida y vuelta).
La posición es una función DETERMINISTA del reloj de simulación:
    s(t) = s0 + v·t   (metros recorridos; módulo la longitud del circuito, o con rebote en el vaivén)
Así el servidor y el navegador calculan la misma posición sin sincronizarse continuamente: el navegador anima el
marcador entre dos interacciones y el servidor recalcula la posición exacta en cuanto el usuario hace algo.
"""
import bisect
import heapq
import math

from .geo import haversine_m


def _vertice_mas_cercano(g, lat, lon):
    k = math.cos(math.radians(lat))
    return min(range(g.n), key=lambda v: (g.lat[v] - lat) ** 2 + ((g.lon[v] - lon) * k) ** 2)


def _camino(g, a, b, bloqueado=()):
    """Vértices del camino más corto (por longitud) de a a b."""
    dist, prev, cola = {a: 0.0}, {}, [(0.0, a)]
    while cola:
        d, u = heapq.heappop(cola)
        if u == b:
            break
        if d > dist.get(u, math.inf):
            continue
        for arco in g.out[u]:
            if arco in bloqueado:
                continue
            v = g.av[arco]
            nd = d + g.length[arco]
            if nd < dist.get(v, math.inf):
                dist[v], prev[v] = nd, u
                heapq.heappush(cola, (nd, v))
    if b not in dist:
        raise ValueError("los puntos de la ronda no están conectados por la red viaria")
    ruta = [b]
    while ruta[-1] != a:
        ruta.append(prev[ruta[-1]])
    return ruta[::-1]


class Ronda:
    def __init__(self, g, puntos, vel_kmh=90.0, fase=0.0, circular=False):
        self.circular = circular
        if circular and len(puntos) > 2:
            puntos = list(puntos) + [puntos[0]]                   # cerrar el circuito
        if len(puntos) < 2:
            raise ValueError("una ronda necesita al menos dos puntos")
        self.v = vel_kmh / 3.6                                    # m/s en tiempo de modelo
        verts = [_vertice_mas_cercano(g, la, lo) for la, lo in puntos]
        ruta = [verts[0]]
        for a, b in zip(verts, verts[1:]):
            if a != b:
                ruta += _camino(g, a, b)[1:]
        self.pts = [[g.lat[v], g.lon[v]] for v in ruta]
        self.cum = [0.0]
        for p, q in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + haversine_m(p[0], p[1], q[0], q[1]))
        self.total = self.cum[-1]
        if self.total < 1.0:
            raise ValueError("ronda de longitud nula")
        self.s0 = (fase % 1.0) * self.total

    def punto(self, s):
        """(lat, lon) tras recorrer s metros."""
        L = self.total
        if self.circular:
            s %= L
        else:
            s %= 2 * L
            if s > L:
                s = 2 * L - s
        i = min(max(bisect.bisect_left(self.cum, s), 1), len(self.cum) - 1)
        f = (s - self.cum[i - 1]) / max(1e-9, self.cum[i] - self.cum[i - 1])
        a, b = self.pts[i - 1], self.pts[i]
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f

    def posicion(self, t_sim):
        """Posición en el instante t_sim (s de simulación desde el inicio)."""
        return self.punto(self.s0 + self.v * t_sim)

    def datos_js(self, ident, t_sim):
        """Datos para animar el marcador en el navegador (ver app.py)."""
        modo = "circular" if self.circular else "vaiven"
        return {"pts": self.pts, "cum": self.cum, "total": self.total, "modo": modo,
                "s0": (self.s0 + self.v * t_sim) % (self.total if self.circular else 2 * self.total), "v": self.v}
