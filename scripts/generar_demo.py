#!/usr/bin/env python3
"""Genera la red viaria FICTICIA de demostración (data/murcia_demo/grafo.graph).

AVISO: NO son carreteras reales. Es una cuadrícula con avenidas, una ronda y calles de un solo sentido
colocada sobre las coordenadas aproximadas de Murcia y alrededores, para poder ejecutar el programa
sin Internet. Para datos reales usad scripts/descargar_osm.py.
"""
import math, os, random, sys
from collections import deque

random.seed(112)
LAT_S, LAT_N, LON_O, LON_E = 37.92, 38.08, -1.27, -1.00
DLAT, DLON = 0.004, 0.005
FILAS = int(round((LAT_N - LAT_S) / DLAT)) + 1
COLS = int(round((LON_E - LON_O) / DLON)) + 1
nid = lambda i, j: i * COLS + j


def hav(a, b):
    r = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


nodos = []
for i in range(FILAS):
    for j in range(COLS):
        nodos.append((LAT_S + i * DLAT + random.uniform(-.0006, .0006),
                      LON_O + j * DLON + random.uniform(-.0008, .0008)))

arcos = []   # (u, v, clase, kmh)
def via(u, v, clase, kmh, doble=True):
    arcos.append((u, v, clase, kmh))
    if doble:
        arcos.append((v, u, clase, kmh))

for i in range(FILAS):
    for j in range(COLS):
        for di, dj in ((0, 1), (1, 0)):
            k, l = i + di, j + dj
            if k >= FILAS or l >= COLS:
                continue
            linea = i if dj == 1 else j
            borde = (i in (0, FILAS - 1) and dj == 1) or (j in (0, COLS - 1) and di == 1)
            if borde:
                via(nid(i, j), nid(k, l), 1, 90)                  # ronda exterior (troncal)
            elif linea % 10 == 0:
                via(nid(i, j), nid(k, l), 2, 70)                  # avenidas (primarias)
            elif linea % 5 == 0:
                via(nid(i, j), nid(k, l), 3, 50)                  # secundarias
            elif random.random() < 0.10:
                continue                                          # hueco: manzana sin conexión
            elif linea % 3 == 0:
                via(nid(i, j), nid(k, l), 4, 40, doble=random.random() < .75)
            else:
                via(nid(i, j), nid(k, l), 5, 30, doble=random.random() < .8)

# Nos quedamos con la componente fuertemente conexa del vértice central (alcanzable ida y vuelta)
N = len(nodos)
ady = [[] for _ in range(N)]; radj = [[] for _ in range(N)]
for u, v, *_ in arcos:
    ady[u].append(v); radj[v].append(u)

def alcanzables(lista, s):
    vis = {s}; q = deque([s])
    while q:
        x = q.popleft()
        for y in lista[x]:
            if y not in vis:
                vis.add(y); q.append(y)
    return vis

centro = nid(FILAS // 2, COLS // 2)
ok = alcanzables(ady, centro) & alcanzables(radj, centro)
orden = sorted(ok)
nuevo = {v: i for i, v in enumerate(orden)}
arcos2 = [(nuevo[u], nuevo[v], c, k) for u, v, c, k in arcos if u in ok and v in ok]

dest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "murcia_demo", "grafo.graph")
os.makedirs(os.path.dirname(dest), exist_ok=True)
with open(dest, "w") as f:
    f.write(f"{len(orden)} {len(arcos2)}\n")
    for v in orden:
        f.write(f"{nodos[v][0]:.6f} {nodos[v][1]:.6f}\n")
    for u, v, c, k in arcos2:
        d = hav(nodos[orden[u]], nodos[orden[v]])
        f.write(f"{u} {v} {d:.2f} {k:.1f} {c}\n")
print(f"{dest}: {len(orden)} vértices, {len(arcos2)} arcos (FICTICIO)")
