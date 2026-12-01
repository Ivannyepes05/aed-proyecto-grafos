"""Red viaria con pesos de tiempo: une los datos del grafo con el motor (C++ o Python).

GRAFOS: el peso de cada arco es el tiempo estimado de recorrido en segundos:
    peso(a) = longitud(a) / velocidad(a) * factor[clase(a)]     (INF si el arco está cortado)
Sin tráfico en tiempo real se usan velocidades medias por tipo de vía (ESTIMACIONES) y un factor de
congestión opcional por clase de vía (por defecto 1.0).
"""
import math

from .engine import crear_motor
from .graph_data import NCLASES


class Red:
    def __init__(self, ruta_grafo, forzar_python=False):
        self.g, self.engine = crear_motor(ruta_grafo, forzar_python)
        self.factor = [1.0] * NCLASES
        self.bloqueado = set()

    @property
    def motor(self):
        return self.engine.nombre

    def peso(self, a):
        """Tiempo (s) de recorrer completo el arco a con el estado actual de la red."""
        if a in self.bloqueado:
            return math.inf
        g = self.g
        return g.length[a] / (g.kmh[a] / 3.6) * self.factor[g.clase[a]]

    # ---- actualización del grafo ----
    def set_factores(self, factores):
        self.factor = list(factores)
        self.engine.set_factores(self.factor)

    def cortar_via(self, arco):
        """Corta el arco y su sentido contrario (una calle cortada lo está en ambos sentidos)."""
        for a in {arco, self.g.rev[arco]} - {-1}:
            self.bloqueado.add(a); self.engine.set_bloqueado(a, True)

    def abrir_via(self, arco):
        for a in {arco, self.g.rev[arco]} - {-1}:
            self.bloqueado.discard(a); self.engine.set_bloqueado(a, False)

    def abrir_todas(self):
        for a in list(self.bloqueado):
            self.abrir_via(a)

    def snap(self, lat, lon):
        return self.engine.snap(lat, lon)

    def route(self, destino, fuentes):
        return self.engine.route(destino, fuentes)

    def cerrar(self):
        self.engine.cerrar()
