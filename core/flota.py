"""Gestión de ambulancias y de bases operativas.

IMPORTANTE: la posición de una ambulancia es independiente de su base. La base es solo una referencia
administrativa. Nunca se coloca una ambulancia en su base al arrancar salvo que el escenario lo indique.
"""
from .models import Ambulancia, Base, Hospital, ESTADOS, DISPONIBLE, EN_CAMINO, OCUPADA, FUERA_SERVICIO
from .engine import Pos


class Flota:
    def __init__(self, red):
        self.red = red
        self.bases = {}
        self.hospitales = {}
        self.ambulancias = {}

    # ---------------- bases ----------------
    def registrar_base(self, id, nombre, lat, lon):
        self.bases[id] = Base(id, nombre, lat, lon)
        return self.bases[id]

    def registrar_hospital(self, id, nombre, lat, lon):
        self.hospitales[id] = Hospital(id, nombre, lat, lon)

    def ambulancias_de_base(self, base_id):
        return [a for a in self.ambulancias.values() if a.base_id == base_id]

    def asignar_a_base(self, amb_id, base_id):
        if base_id not in self.bases:
            raise KeyError(f"Base desconocida: {base_id}")
        self.ambulancias[amb_id].base_id = base_id        # no mueve la ambulancia

    # ---------------- ambulancias ----------------
    def registrar_ambulancia(self, id, base_id, lat, lon, estado=DISPONIBLE, vel_kmh=60.0, patrulla=False,
                             radio_patrulla_m=3000.0):
        if id in self.ambulancias:
            raise ValueError(f"Ambulancia duplicada: {id}")
        if base_id not in self.bases:
            raise KeyError(f"Base desconocida: {base_id}")
        a = Ambulancia(id=id, base_id=base_id, lat=lat, lon=lon, estado=estado, vel_kmh=vel_kmh, patrulla=patrulla,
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
