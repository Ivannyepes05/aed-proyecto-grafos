# Dataset: Región de Murcia

> Datos reales © colaboradores de OpenStreetMap (licencia ODbL: https://www.openstreetmap.org/copyright).

- **Fichero**: `data/murcia/grafo.graph` (+ `region.json` con las zonas y `flotas/` con las ambulancias)
- **Procedencia**: Descargado con `python3 scripts/descargar_osm.py` (osmnx → API Overpass de OpenStreetMap), red `drive`, simplificada, componente fuertemente conexa.
- **Fecha de generación de este informe**: 2026-12-19
- **SHA-256 de grafo.graph**: `e9ac927c1734d0d934dc8eec566f2237b6c426e412b7a702da121f5d9861ee6a`

## Estadísticas
| | |
|---|---|
| Vértices (intersecciones) | 88,621 |
| Arcos dirigidos (tramos) | 213,580 |
| Arcos con sentido contrario (calles de doble sentido) | 170,236 (80 %) |
| Arcos de un solo sentido | 43,344 (20 %) |
| Longitud total de arcos | 33,446.2 km |
| Caja geográfica | lat 37.3774 … 38.7360 · lon -2.3258 … -0.6898 |

| Clase de vía | Arcos | km | Velocidades usadas (km/h) |
|---|---|---|---|
| autovía (motorway) | 1,787 | 1,493.1 | 30, 40, 50, 55, 60, 67, 70, 77, 80, 85, 87, 90, 100, 109, 110, 120 |
| troncal (trunk) | 4,293 | 1,232.6 | 30, 40, 45, 50, 60, 61, 70, 72, 73, 80, 85, 90, 95, 100 |
| primaria | 14,331 | 2,119.5 | 20, 25, 30, 33, 35, 40, 45, 48, 49, 50, 55, 57, 60, 63, 65, 67, 70, 75, 77, 80, 85, 90 |
| secundaria | 16,546 | 3,399.7 | 20, 30, 35, 40, 41, 45, 48, 50, 55, 60, 67, 70, 75, 90 |
| terciaria | 7,072 | 1,312.0 | 20, 30, 35, 40, 42, 45, 50, 55, 60, 70, 80 |
| urbana / otras | 169,551 | 23,889.3 | 10, 20, 25, 28, 30, 32, 35, 39, 40, 45, 50, 55, 60, 70, 80, 90 |

## Los tres conjuntos de datos de este escenario
| Dataset | Fichero | Contenido |
|---|---|---|
| 1. Calles | `grafo.graph` | red viaria dirigida (estadísticas de arriba) |
| 2. Región | `region.json` | centro del mapa y 15 zonas |
| 3. Flotas | `flotas/*.json` | ambulancias y su posición inicial |

| Fichero | Flota | Ambulancias |
|---|---|---|
| `flotas/estandar.json` | Flota estándar (15 ambulancias) | 15 |
| `flotas/reducida.json` | Flota reducida (6 ambulancias) | 6 |

Separarlos permite cambiar de ciudad (otro grafo) o de escenario de flota sin tocar el resto.
Las coordenadas de las ambulancias son **aproximadas**: verificadlas en un mapa.

## Formato de `grafo.graph` (texto plano)
```
n m
<lat> <lon>                                  (n líneas: vértice i)
<u> <v> <longitud_m> <vel_kmh> <clase>       (m líneas: arco dirigido u→v)
```
Peso usado por los algoritmos: tiempo (s) = longitud / velocidad × factor de tráfico. Las velocidades son **estimaciones** (medias por tipo de vía).

## Cómo verificar que tenéis el mismo fichero
`sha256sum data/murcia/grafo.graph` debe dar la huella de arriba (Linux/macOS; en Windows: `certutil -hashfile grafo.graph SHA256`).
