# Dataset: Murcia y alrededores (DEMO ficticia, sin Internet)

> ⚠️ **DATASET FICTICIO**: red de cuadrícula generada por `scripts/generar_demo.py`. NO son carreteras reales y NO debe usarse para extraer conclusiones.

- **Fichero**: `data/murcia_demo/grafo.graph` (+ `region.json` con zonas, bases, hospitales y ambulancias iniciales)
- **Procedencia**: Generado con `python3 scripts/generar_demo.py` (semilla fija: siempre produce el mismo fichero).
- **Fecha de generación de este informe**: 2026-12-01
- **SHA-256 de grafo.graph**: `12b05792ed58dd00c981ecab54129f271cb3f92d6e2331b1054164c5885772d5`

## Estadísticas
| | |
|---|---|
| Vértices (intersecciones) | 2,252 |
| Arcos dirigidos (tramos) | 7,439 |
| Arcos con sentido contrario (calles de doble sentido) | 6,764 (91 %) |
| Arcos de un solo sentido | 675 (9 %) |
| Longitud total de arcos | 3,309.2 km |
| Caja geográfica | lat 37.9194 … 38.0806 · lon -1.2707 … -0.9993 |

| Clase de vía | Arcos | km | Velocidades usadas (km/h) |
|---|---|---|---|
| autovía (motorway) | 0 | 0.0 |  |
| troncal (trunk) | 376 | 166.6 | 90 |
| primaria | 724 | 322.1 | 70 |
| secundaria | 832 | 370.1 | 50 |
| terciaria | 1,801 | 800.0 | 40 |
| urbana / otras | 3,706 | 1,650.4 | 30 |

## Los tres conjuntos de datos de este escenario
| Dataset | Fichero | Contenido |
|---|---|---|
| 1. Calles | `grafo.graph` | red viaria dirigida (estadísticas de arriba) |
| 2. Lugares fijos | `region.json` | 8 zonas, 6 bases operativas, 3 hospitales |
| 3. Flotas | `flotas/*.json` | ambulancias y su posición inicial (independiente de su base): |

| Fichero | Flota | Ambulancias |
|---|---|---|
| `flotas/estandar.json` | Flota estándar (9 ambulancias dispersas) | 9 |
| `flotas/reducida.json` | Flota reducida (4 ambulancias, turno de noche) | 4 |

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
`sha256sum data/murcia_demo/grafo.graph` debe dar la huella de arriba (Linux/macOS; en Windows: `certutil -hashfile grafo.graph SHA256`).
