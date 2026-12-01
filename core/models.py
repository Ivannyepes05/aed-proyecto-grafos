"""Modelos de datos del sistema (sin lógica de grafos)."""
from dataclasses import dataclass, field
from typing import Optional

DISPONIBLE, EN_CAMINO, OCUPADA, FUERA_SERVICIO = "disponible", "en_camino", "ocupada", "fuera_de_servicio"
ESTADOS = (DISPONIBLE, EN_CAMINO, OCUPADA, FUERA_SERVICIO)

PENDIENTE, ASIGNADA, ATENDIENDO, FINALIZADA = "pendiente", "asignada", "atendiendo", "finalizada"


@dataclass
class Base:
    id: str
    nombre: str
    lat: float
    lon: float


@dataclass
class Hospital:
    id: str
    nombre: str
    lat: float
    lon: float


@dataclass
class Ambulancia:
    id: str
    base_id: str                     # base de REFERENCIA: no determina la posición actual
    lat: float                       # coordenadas actuales (reales o simuladas)
    lon: float
    arco: int = -1                   # ubicación en la red: arco dirigido más cercano...
    t: float = 0.0                   # ...y fracción recorrida de ese arco
    snap_lat: float = 0.0            # punto de la carretera asociado
    snap_lon: float = 0.0
    estado: str = DISPONIBLE
    vel_kmh: float = 60.0            # velocidad estimada de referencia (patrulla)
    eta_s: Optional[float] = None    # tiempo estimado de llegada a su emergencia (si en camino)
    emergencia_id: Optional[int] = None
    patrulla: bool = False
    centro_patrulla: Optional[tuple] = None
    radio_patrulla_m: float = 3000.0
    version: int = 0                 # se incrementa cada vez que cambia la posición/estado (control de concurrencia)
    segs: list = field(default_factory=list)   # ruta en curso: [(arco, t0, t1), ...]
    seg_i: int = 0


@dataclass
class Emergencia:
    id: int
    lat: float
    lon: float
    arco: int
    t: float
    snap_lat: float
    snap_lon: float
    dist_via_m: float
    acceso_complicado: bool
    descripcion: str = "Llamada al 112"
    estado: str = PENDIENTE
    ambulancia_id: Optional[str] = None
    eta_s: Optional[float] = None
    ruta: list = field(default_factory=list)       # polilínea [(lat, lon), ...] de la ruta asignada
    dist_ruta_m: float = 0.0
    candidatos: list = field(default_factory=list) # tabla de ETAs calculados al asignar
    nota: str = ""
    creada_s: float = 0.0
