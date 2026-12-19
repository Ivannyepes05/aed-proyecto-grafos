"""Gestión de ambulancias: posición sobre la red viaria y estado."""
from .models import Ambulancia, ESTADOS, DISPONIBLE, EN_CAMINO, FUERA_SERVICIO
from .engine import Pos


class Flota:
    def __init__(self, red):
        self.red = red
        self.ambulancias = {}

    # ---------------- ambulancias ----------------
    def registrar_ambulancia(self, id, lat, lon, estado=DISPONIBLE, vel_kmh=60.0, patrulla=False,
                             radio_patrulla_m=3000.0):
        if id in self.ambulancias:
            raise ValueError(f"Ambulancia duplicada: {id}")
        a = Ambulancia(id=id, lat=lat, lon=lon, estado=estado, vel_kmh=vel_kmh, patrulla=patrulla,
                       radio_patrulla_m=radio_patrulla_m)
        self.ambulancias[id] = a
        self.colocar(a, lat, lon)
        a.centro_patrulla = (a.snap_lat, a.snap_lon)
        return a

    def colocar(self, amb, lat, lon):
        """Ubica la ambulancia en cualquier coordenada: localiza el TRAMO más cercano del grafo (proyección)."""
        s = self.red.snap(lat, lon)
        amb.lat, amb.lon = lat, lon
        amb.arco, amb.t = s.arco, s.t
        amb.snap_lat, amb.snap_lon = s.lat, s.lon
        amb.version += 1
        return s

    def mover_a_posicion(self, amb, arco, t):
        """Actualización durante la simulación: ya estamos sobre la red, no hace falta snap."""
        amb.arco, amb.t = arco, t
        amb.lat, amb.lon = self.red.g.punto(arco, t)
        amb.snap_lat, amb.snap_lon = amb.lat, amb.lon
        amb.version += 1

    def pos(self, amb):
        return Pos(amb.arco, amb.t)

    def disponibles(self):
        return [a for a in self.ambulancias.values() if a.estado == DISPONIBLE]

    def fuera_de_servicio(self, amb_id, valor=True):
        a = self.ambulancias[amb_id]
        if valor:
            if a.estado == EN_CAMINO:
                raise ValueError("La ambulancia está en camino: finalizad antes la intervención")
            a.estado = FUERA_SERVICIO
        elif a.estado == FUERA_SERVICIO:
            a.estado = DISPONIBLE
        a.version += 1

    def resumen_estados(self):
        r = {e: 0 for e in ESTADOS}
        for a in self.ambulancias.values():
            r[a.estado] += 1
        return r
