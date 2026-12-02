"""Carga de escenarios y ensamblado del sistema completo.

Un escenario es una carpeta data/<nombre>/ con TRES conjuntos de datos independientes:
    grafo.graph        1) red viaria (OpenStreetMap real o ficticia): las calles
    region.json        2) lugares fijos: metadatos, zonas, bases operativas y hospitales
    flotas/<f>.json   3) flotas: ambulancias y su posición inicial (puede haber varias flotas por región)
Para ampliar a otra provincia/país solo hay que añadir otra carpeta (scripts/descargar_osm.py); el código
no contiene ninguna coordenada ni municipio concreto.
"""
import json
import os

from .dispatch import Despacho
from .flota import Flota
from .models import DISPONIBLE
from .movimiento import Ronda
from .red import Red
from .simulation import Simulacion

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "data")


def listar_flotas(carpeta):
    """{id_flota: nombre} de las flotas disponibles en data/<carpeta>/flotas/."""
    d = os.path.join(DATOS, carpeta, "flotas")
    out = {}
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".json"):
                with open(os.path.join(d, f), encoding="utf-8") as fh:
                    out[f[:-5]] = json.load(fh)["nombre"]
    return out


def listar_escenarios():
    out = {}
    if os.path.isdir(DATOS):
        for d in sorted(os.listdir(DATOS)):
            if (os.path.exists(os.path.join(DATOS, d, "region.json")) and os.path.exists(os.path.join(DATOS, d, "grafo.graph"))
                    and listar_flotas(d)):
                with open(os.path.join(DATOS, d, "region.json"), encoding="utf-8") as f:
                    out[d] = json.load(f)["nombre"]
    return out


class Sistema:
    def __init__(self, carpeta, forzar_python=False, flota="estandar"):
        self.carpeta = carpeta
        flotas = listar_flotas(carpeta)
        if not flotas:
            raise FileNotFoundError(f"data/{carpeta}/flotas/ no contiene ninguna flota (.json)")
        self.flota_id = flota if flota in flotas else next(iter(flotas))
        with open(os.path.join(DATOS, carpeta, "region.json"), encoding="utf-8") as f:
            self.region = json.load(f)
        self.red = Red(os.path.join(DATOS, carpeta, "grafo.graph"), forzar_python)
        self.reiniciar()

    def reiniciar(self):
        """(Re)crea flota, despacho y simulación con el estado inicial del escenario (la red se conserva)."""
        self.red.abrir_todas()
        self.red.set_factores([1.0] * 6)
        r = self.region
        with open(os.path.join(DATOS, self.carpeta, "flotas", self.flota_id + ".json"), encoding="utf-8") as f:
            self.datos_flota = json.load(f)
        ambulancias = self.datos_flota["ambulancias"]
        self.flota = Flota(self.red)
        for b in r["bases"]:
            self.flota.registrar_base(b["id"], b["nombre"], b["lat"], b["lon"])
        for h in r.get("hospitales", []):
            self.flota.registrar_hospital(h["id"], h["nombre"], h["lat"], h["lon"])
        self.rondas = {}
        for a in ambulancias:           # posición inicial propia de cada ambulancia, NO la de su base
            lat, lon = a["lat"], a["lon"]
            if a.get("movimiento"):     # ambulancia en ronda: circula de ida y vuelta por la red entre varios puntos
                m = a["movimiento"]
                ronda = Ronda(self.red.g, m["puntos"], a.get("vel_kmh", 90.0), m.get("fase", 0.0), m.get("circular", False))
                self.rondas[a["id"]] = ronda
                lat, lon = ronda.posicion(0.0)
            self.flota.registrar_ambulancia(a["id"], a["base"], lat, lon, a.get("estado", "disponible"),
                                            a.get("vel_kmh", 60.0))
        self._t_real, self._factor_t = None, 0.0
        self.despacho = Despacho(self.red, self.flota, umbral_acceso_m=r.get("umbral_acceso_m", 300.0))
        self.sim = Simulacion(self.red, self.flota, self.despacho)
        for a in ambulancias:
            if a.get("patrulla"):
                self.sim.iniciar_patrulla(a["id"], a.get("radio_patrulla_m", 3000.0))

    def avanzar(self, ahora_s, factor):
        """Hace avanzar el reloj de simulación hasta el instante real `ahora_s`.

        factor = segundos de simulación por segundo real (0 = en pausa). Se aplica el factor que estaba vigente
        desde la última llamada. Las ambulancias EN CAMINO siguen su ruta (y llegan si les toca); las DISPONIBLES con
        ronda se colocan donde les corresponde en su recorrido. Al dejar de estar disponibles abandonan su ronda y,
        cuando vuelven a estarlo, se quedan donde terminaron (no saltan de nuevo a su circuito).
        """
        if self._t_real is not None and self._factor_t > 0:
            dt = min(max(0.0, ahora_s - self._t_real) * self._factor_t, 12 * 3600.0)
            if dt > 0:
                self.sim.paso(dt)
                self.despacho.asignar_pendientes()
        self._t_real, self._factor_t = ahora_s, float(factor)
        for ident in list(self.rondas):
            a = self.flota.ambulancias[ident]
            if a.estado != DISPONIBLE:
                del self.rondas[ident]          # atendió una emergencia (o está fuera de servicio): ya no hace ronda
            else:
                self.flota.colocar(a, *self.rondas[ident].posicion(self.sim.reloj_s))

    def cambiar_flota(self, flota_id):
        """Carga otra flota sobre la misma red y los mismos lugares (no se vuelve a leer el grafo)."""
        if flota_id not in listar_flotas(self.carpeta):
            raise KeyError(flota_id)
        self.flota_id = flota_id
        self.reiniciar()

    def cerrar(self):
        self.red.cerrar()
