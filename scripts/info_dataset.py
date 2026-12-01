#!/usr/bin/env python3
"""Documenta un dataset (escenario): estadísticas, procedencia y huella SHA-256 -> data/<escenario>/DATASET.md

Uso:  python3 scripts/info_dataset.py [escenario]        (por defecto murcia_demo)
Ejecutadlo tras descargar los datos reales (scripts/descargar_osm.py) y subid el DATASET.md generado al repositorio.
"""
import hashlib, json, os, sys
from datetime import date

NOMBRES = ["autovía (motorway)", "troncal (trunk)", "primaria", "secundaria", "terciaria", "urbana / otras"]
esc = sys.argv[1] if len(sys.argv) > 1 else "murcia_demo"
carpeta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", esc)
ruta = os.path.join(carpeta, "grafo.graph")
region = json.load(open(os.path.join(carpeta, "region.json"), encoding="utf-8"))

with open(ruta, "rb") as f:
    sha = hashlib.sha256(f.read()).hexdigest()
with open(ruta, encoding="utf-8") as f:
    n, m = map(int, f.readline().split())
    lat, lon = [], []
    for _ in range(n):
        a, b = f.readline().split()[:2]; lat.append(float(a)); lon.append(float(b))
    n_clase, km_clase, doble, vel = [0] * 6, [0.0] * 6, 0, {}
    pares = set(); arcos = []
    for _ in range(m):
        u, v, l, k, c = f.readline().split()[:5]
        u, v, l, c = int(u), int(v), float(l), int(c)
        n_clase[c] += 1; km_clase[c] += l / 1000; arcos.append((u, v)); pares.add((u, v))
        vel.setdefault(c, set()).add(round(float(k)))
    doble = sum(1 for (u, v) in arcos if (v, u) in pares)

fict = region.get("ficticio", False)
flotas = {}
d_fl = os.path.join(carpeta, "flotas")
if os.path.isdir(d_fl):
    for fn in sorted(os.listdir(d_fl)):
        if fn.endswith(".json"):
            j = json.load(open(os.path.join(d_fl, fn), encoding="utf-8"))
            flotas[fn] = (j["nombre"], len(j["ambulancias"]))
filas_flotas = "\n".join(f"| `flotas/{fn}` | {nom} | {n} |" for fn, (nom, n) in flotas.items())
aviso = ("> ⚠️ **DATASET FICTICIO**: red de cuadrícula generada por `scripts/generar_demo.py`. NO son carreteras reales y "
         "NO debe usarse para extraer conclusiones.\n" if fict else
         "> Datos reales © colaboradores de OpenStreetMap (licencia ODbL: https://www.openstreetmap.org/copyright).\n")
procedencia = ("Generado con `python3 scripts/generar_demo.py` (semilla fija: siempre produce el mismo fichero)." if fict else
               "Descargado con `python3 scripts/descargar_osm.py` (osmnx → API Overpass de OpenStreetMap), red `drive`, "
               "simplificada, componente fuertemente conexa.")
filas = "\n".join(f"| {NOMBRES[c]} | {n_clase[c]:,} | {km_clase[c]:,.1f} | {', '.join(str(x) for x in sorted(vel.get(c, [])))} |"
                  for c in range(6))
txt = f"""# Dataset: {region['nombre']}

{aviso}
- **Fichero**: `data/{esc}/grafo.graph` (+ `region.json` con zonas, bases, hospitales y ambulancias iniciales)
- **Procedencia**: {procedencia}
- **Fecha de generación de este informe**: {date.today().isoformat()}
- **SHA-256 de grafo.graph**: `{sha}`

## Estadísticas
| | |
|---|---|
| Vértices (intersecciones) | {n:,} |
| Arcos dirigidos (tramos) | {m:,} |
| Arcos con sentido contrario (calles de doble sentido) | {doble:,} ({100 * doble / m:.0f} %) |
| Arcos de un solo sentido | {m - doble:,} ({100 * (m - doble) / m:.0f} %) |
| Longitud total de arcos | {sum(km_clase):,.1f} km |
| Caja geográfica | lat {min(lat):.4f} … {max(lat):.4f} · lon {min(lon):.4f} … {max(lon):.4f} |

| Clase de vía | Arcos | km | Velocidades usadas (km/h) |
|---|---|---|---|
{filas}

## Los tres conjuntos de datos de este escenario
| Dataset | Fichero | Contenido |
|---|---|---|
| 1. Calles | `grafo.graph` | red viaria dirigida (estadísticas de arriba) |
| 2. Lugares fijos | `region.json` | {len(region.get('zonas', []))} zonas, {len(region.get('bases', []))} bases operativas, {len(region.get('hospitales', []))} hospitales |
| 3. Flotas | `flotas/*.json` | ambulancias y su posición inicial (independiente de su base): |

| Fichero | Flota | Ambulancias |
|---|---|---|
{filas_flotas}

Separarlos permite cambiar de ciudad (otro grafo) o de escenario de flota sin tocar el resto.
Las coordenadas de bases, hospitales y ambulancias son **aproximadas**: verificadlas en un mapa.

## Formato de `grafo.graph` (texto plano)
```
n m
<lat> <lon>                                  (n líneas: vértice i)
<u> <v> <longitud_m> <vel_kmh> <clase>       (m líneas: arco dirigido u→v)
```
Peso usado por los algoritmos: tiempo (s) = longitud / velocidad × factor de tráfico. Las velocidades son **estimaciones** (medias por tipo de vía).

## Cómo verificar que tenéis el mismo fichero
`sha256sum data/{esc}/grafo.graph` debe dar la huella de arriba (Linux/macOS; en Windows: `certutil -hashfile grafo.graph SHA256`).
"""
salida = os.path.join(carpeta, "DATASET.md")
open(salida, "w", encoding="utf-8").write(txt)
print(f"{salida} generado ({n:,} vértices, {m:,} arcos, sha256 {sha[:12]}…)")
