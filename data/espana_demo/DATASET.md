# Dataset: España peninsular (DEMO ficticia: autovías aproximadas entre ciudades)

> ⚠️ **DATASET FICTICIO**: red de cuadrícula generada por `scripts/generar_demo.py`. NO son carreteras reales y NO debe usarse para extraer conclusiones.

- **Fichero**: `data/espana_demo/grafo.graph` (+ `region.json` con zonas, bases, hospitales y ambulancias iniciales)
- **Procedencia**: Generado con `python3 scripts/generar_demo.py` (semilla fija: siempre produce el mismo fichero).
- **Fecha de generación de este informe**: 2026-12-02
- **SHA-256 de grafo.graph**: `aa6b2fb8b8706f528c20c7c21d5a1c0dab48f3360cb5cbb410060d4914838967`

## Estadísticas
| | |
|---|---|
| Vértices (intersecciones) | 2,389 |
| Arcos dirigidos (tramos) | 5,836 |
| Arcos con sentido contrario (calles de doble sentido) | 5,836 (100 %) |
| Arcos de un solo sentido | 0 (0 %) |
| Longitud total de arcos | 37,057.4 km |
| Caja geográfica | lat 36.1408 … 43.5770 · lon -8.7474 … 2.9600 |

| Clase de vía | Arcos | km | Velocidades usadas (km/h) |
|---|---|---|---|
| autovía (motorway) | 1,338 | 10,849.3 | 100 |
| troncal (trunk) | 1,116 | 9,044.6 | 90 |
| primaria | 1,686 | 13,561.5 | 80 |
| secundaria | 1,272 | 2,581.8 | 50 |
| terciaria | 424 | 1,020.3 | 40 |
| urbana / otras | 0 | 0.0 |  |

## Los tres conjuntos de datos de este escenario
| Dataset | Fichero | Contenido |
|---|---|---|
| 1. Calles | `grafo.graph` | red viaria dirigida (estadísticas de arriba) |
| 2. Lugares fijos | `region.json` | 56 zonas, 8 bases operativas, 10 hospitales |
| 3. Flotas | `flotas/*.json` | ambulancias y su posición inicial (independiente de su base): |

| Fichero | Flota | Ambulancias |
|---|---|---|
| `flotas/estandar.json` | Flota estándar (3 en bases, 5 en la calle, 12 en ronda) | 20 |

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
`sha256sum data/espana_demo/grafo.graph` debe dar la huella de arriba (Linux/macOS; en Windows: `certutil -hashfile grafo.graph SHA256`).
