"""Motor de grafos: envoltorio del motor C++ y motor Python equivalente.

Ambos implementan la misma interfaz y el mismo algoritmo (ver engine/engine.cpp y docs/dijkstra.md):
    snap(lat, lon)                    -> Snap       (tramo más cercano + posición proyectada)
    route(destino, fuentes)           -> {id: Resultado}   (un Dijkstra inverso desde la emergencia)
    set_factores(f) / set_bloqueado(arco, bool)         (actualización del grafo)
"""
import heapq
import math
import os
import subprocess
from dataclasses import dataclass, field

import numpy as np

from .graph_data import GraphData, NCLASES

INF = math.inf
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class Pos:
    """Posición sobre la red: arco dirigido y fracción t∈[0,1] recorrida desde su origen."""
    arco: int
    t: float


@dataclass
class Snap:
    arco: int
    t: float
    lat: float
    lon: float
    dist_m: float      # distancia de la coordenada original a la carretera


@dataclass
class Resultado:
    id: object
    eta_s: float                 # inf si no hay ruta
    salida: int = -1             # vértice por el que la ambulancia entra en la red
    directo: int = -1            # arco si ambulancia y emergencia comparten tramo
    arcos: list = field(default_factory=list)   # arcos completos entre salida y entrada

    @property
    def alcanzable(self):
        return self.eta_s < INF


# ---------------------------------------------------------------- motor Python
class PyEngine:
    nombre = "Python (heapq)"

    def __init__(self, g: GraphData):
        self.g = g
        self.factor = [1.0] * NCLASES
        self.bloq = [False] * g.m
        self.w = [0.0] * g.m
        self.radj = [[] for _ in range(g.n)]
        for a in range(g.m):
            self.radj[g.av[a]].append(a)
        self._recalcular()
        # arrays para el snap vectorizado
        self._ulat = np.array([g.lat[u] for u in g.au]); self._ulon = np.array([g.lon[u] for u in g.au])
        self._vlat = np.array([g.lat[v] for v in g.av]); self._vlon = np.array([g.lon[v] for v in g.av])

    def _peso(self, a):
        g = self.g
        return INF if self.bloq[a] else g.length[a] / (g.kmh[a] / 3.6) * self.factor[g.clase[a]]

    def _recalcular(self):
        self.w = [self._peso(a) for a in range(self.g.m)]

    def set_factores(self, f):
        self.factor = list(f); self._recalcular()

    def set_bloqueado(self, arco, valor):
        self.bloq[arco] = bool(valor); self.w[arco] = self._peso(arco)

    def snap(self, lat, lon):
        k_lat, k_lon = 110574.0, 111320.0 * math.cos(math.radians(lat))
        ax, ay = (self._ulon - lon) * k_lon, (self._ulat - lat) * k_lat
        bx, by = (self._vlon - lon) * k_lon, (self._vlat - lat) * k_lat
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(l2 > 0, np.clip(-(ax * dx + ay * dy) / l2, 0, 1), 0.0)
        px, py = ax + t * dx, ay + t * dy
        d = np.hypot(px, py)
        i = int(np.argmin(d))
        return Snap(i, float(t[i]), lat + float(py[i]) / k_lat, lon + float(px[i]) / k_lon, float(d[i]))

    def route(self, destino: Pos, fuentes):
        g, w = self.g, self.w
        ta, tt = destino.arco, destino.t
        r = g.rev[ta]
        dist = [INF] * g.n
        sig = [-1] * g.n
        pq = []

        def init(x, d):
            if d < dist[x]:
                dist[x] = d; heapq.heappush(pq, (d, x))

        if w[ta] < INF:
            init(g.au[ta], tt * w[ta])
        if r >= 0 and w[r] < INF:
            init(g.av[ta], (1 - tt) * w[r])
        while pq:                                   # DIJKSTRA sobre el grafo invertido
            d, x = heapq.heappop(pq)
            if d > dist[x]:
                continue
            for a in self.radj[x]:
                if w[a] == INF:
                    continue
                y = g.au[a]
                nd = d + w[a]
                if nd < dist[y]:
                    dist[y] = nd; sig[y] = a; heapq.heappush(pq, (nd, y))
        objetivos = []
        if w[ta] < INF:
            objetivos.append((ta, tt))
        if r >= 0 and w[r] < INF:
            objetivos.append((r, 1 - tt))

        res = {}
        for fid, p in fuentes:
            b, tb = p.arco, p.t
            rb = g.rev[b]
            best, salida, directo = INF, -1, -1
            if w[b] < INF and dist[g.av[b]] < INF:
                c = (1 - tb) * w[b] + dist[g.av[b]]
                if c < best:
                    best, salida, directo = c, g.av[b], -1
            if rb >= 0 and w[rb] < INF and dist[g.au[b]] < INF:
                c = tb * w[rb] + dist[g.au[b]]
                if c < best:
                    best, salida, directo = c, g.au[b], -1
            pos = [(b, tb)] + ([(rb, 1 - tb)] if rb >= 0 else [])
            for pa, pt in pos:
                for oa, ot in objetivos:
                    if pa == oa and pt <= ot + 1e-12 and w[pa] < INF:
                        c = (ot - pt) * w[pa]
                        if c < best:
                            best, salida, directo = c, -1, pa
            R = Resultado(fid, best)
            if best < INF:
                R.salida, R.directo = salida, directo
                if directo < 0:
                    x = salida
                    while sig[x] != -1:
                        R.arcos.append(sig[x]); x = g.av[sig[x]]
            res[fid] = R
        return res

    def cerrar(self):
        pass


# ---------------------------------------------------------------- motor C++
class CppEngine:
    nombre = "C++ (engine/engine)"

    def __init__(self, g: GraphData, ruta_grafo: str, binario: str):
        self.g = g
        self._binario, self._grafo = binario, os.path.abspath(ruta_grafo)
        self._factores, self._bloqueados = None, set()      # estado que hay que reponer si se reinicia
        self._arrancar()

    def _arrancar(self):
        self.p = subprocess.Popen([self._binario], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        r = self._intercambiar(f"LOAD {self._grafo}\n", 1)[0]
        if not r.startswith("OK"):
            raise RuntimeError(r)
        if self._factores:
            self._intercambiar(self._factores, 1)
        for arco in self._bloqueados:
            self._intercambiar(f"BLOCK {arco} 1\n", 1)

    def _intercambiar(self, mensaje, n_lineas):
        self.p.stdin.write(mensaje); self.p.stdin.flush()
        lineas = [self.p.stdout.readline() for _ in range(n_lineas)]
        if not all(lineas):
            raise BrokenPipeError("el motor C++ ha terminado")
        return [x.strip() for x in lineas]

    def _enviar(self, mensaje, n_lineas=1):
        try:
            return self._intercambiar(mensaje, n_lineas)
        except OSError:                                     # el proceso ha muerto: se reinicia y se reintenta
            self._descartar()
            self._arrancar()
            return self._intercambiar(mensaje, n_lineas)

    def _descartar(self):
        self.p.kill(); self.p.wait()
        for tuberia in (self.p.stdin, self.p.stdout):
            try:
                tuberia.close()
            except OSError:                                 # quedaban datos sin enviar al proceso muerto
                pass

    def _cmd(self, linea):
        return self._enviar(linea + "\n")[0]

    def set_factores(self, f):
        self._factores = "FACTORS " + " ".join(str(x) for x in f) + "\n"
        self._enviar(self._factores)

    def set_bloqueado(self, arco, valor):
        self._cmd(f"BLOCK {arco} {int(bool(valor))}")
        (self._bloqueados.add if valor else self._bloqueados.discard)(arco)

    def snap(self, lat, lon):
        p = self._cmd(f"SNAP {lat!r} {lon!r}").split()
        return Snap(int(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5]))

    def route(self, destino: Pos, fuentes):
        fuentes = list(fuentes)
        msg = f"ROUTE {destino.arco} {destino.t!r} {len(fuentes)}\n" + "".join(
            f"{i} {p.arco} {p.t!r}\n" for i, (_, p) in enumerate(fuentes))
        res = {}
        for linea in self._enviar(msg, len(fuentes)):
            q = linea.split()
            fid = fuentes[int(q[1])][0]
            eta = float(q[2])
            R = Resultado(fid, INF if eta < 0 else eta)
            if eta >= 0:
                R.salida, R.directo = int(q[3]), int(q[4])
                R.arcos = [int(x) for x in q[6:6 + int(q[5])]]
            res[fid] = R
        return res

    def cerrar(self):
        try:
            self.p.stdin.write("QUIT\n"); self.p.stdin.flush(); self.p.wait(timeout=2)
        except Exception:
            self.p.kill()


def compilar_motor():
    """Intenta compilar engine/engine.cpp si no existe el binario. Devuelve la ruta o None."""
    carpeta = os.path.join(RAIZ, "engine")
    binario = os.path.join(carpeta, "engine.exe" if os.name == "nt" else "engine")
    if os.path.exists(binario):
        return binario
    try:
        subprocess.run(["g++", "-O2", "-std=c++17", "-o", binario, os.path.join(carpeta, "engine.cpp")],
                       check=True, capture_output=True)
        return binario
    except Exception:
        return None


def crear_motor(ruta_grafo, forzar_python=False):
    g = GraphData.cargar(ruta_grafo)
    if not forzar_python:
        binario = compilar_motor()
        if binario:
            try:
                return g, CppEngine(g, ruta_grafo, binario)
            except Exception:
                pass
    return g, PyEngine(g)
