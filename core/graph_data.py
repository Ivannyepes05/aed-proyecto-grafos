"""Carga de datos geográficos (red viaria) desde un fichero .graph, independiente de la región.

Formato (texto plano, mismo que lee el motor C++):
    n m
    <lat> <lon>                                    (n líneas: vértice i)
    <u> <v> <longitud_m> <vel_kmh> <clase>         (m líneas: arco dirigido u->v)
clase: 0 motorway, 1 trunk, 2 primary, 3 secondary, 4 tertiary, 5 resto.
"""
from dataclasses import dataclass, field
from .geo import interpolar

NCLASES = 6
NOMBRE_CLASE = ["autovía", "troncal", "primaria", "secundaria", "terciaria", "urbana/otras"]


@dataclass
class GraphData:
    lat: list
    lon: list
    au: list          # origen de cada arco
    av: list          # destino de cada arco
    length: list      # metros
    kmh: list
    clase: list
    rev: list = field(default_factory=list)   # arco inverso (-1 si es de un solo sentido)
    out: list = field(default_factory=list)   # arcos salientes por vértice (para la simulación)

    @property
    def n(self):
        return len(self.lat)

    @property
    def m(self):
        return len(self.au)

    @classmethod
    def cargar(cls, ruta):
        with open(ruta, encoding="utf-8") as f:
            n, m = map(int, f.readline().split())
            lat, lon = [], []
            for _ in range(n):
                a, b = f.readline().split()[:2]
                lat.append(float(a)); lon.append(float(b))
            au, av, ln, kmh, cl = [], [], [], [], []
            for _ in range(m):
                p = f.readline().split()
                au.append(int(p[0])); av.append(int(p[1])); ln.append(float(p[2]))
                k = float(p[3]); kmh.append(k if k > 0 else 30.0)
                c = int(p[4]); cl.append(c if 0 <= c < NCLASES else NCLASES - 1)
        g = cls(lat, lon, au, av, ln, kmh, cl)
        g._indexar()
        return g

    def _indexar(self):
        mejor = {}
        self.out = [[] for _ in range(self.n)]
        for i in range(self.m):
            self.out[self.au[i]].append(i)
            k = (self.au[i], self.av[i])
            if k not in mejor or self.length[i] < self.length[mejor[k]]:
                mejor[k] = i
        # el arco inverso es el v->u más corto (misma regla que el motor C++)
        self.rev = [mejor.get((self.av[i], self.au[i]), -1) for i in range(self.m)]

    def punto(self, arco, t):
        u, v = self.au[arco], self.av[arco]
        return interpolar(self.lat[u], self.lon[u], self.lat[v], self.lon[v], t)
