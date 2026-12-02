# 🚑 Asignación inteligente de ambulancias del 112 mediante grafos

Simulador del centro de coordinación 112 para Murcia y alrededores. Al recibir una llamada, calcula con **Dijkstra** el
tiempo de llegada de cada ambulancia **desde su posición actual** (no desde su base) y envía la más rápida.
Actividad de AED1, tema 4 (Grafos): el núcleo de grafos está en **C++** y la interfaz en Python/Streamlit.

> ⚠️ Los escenarios incluidos (`espana_demo`, de toda la España peninsular, y `murcia_demo`) son **redes viarias FICTICIAS**
> (`espana_demo` se genera con `scripts/generar_espana.py`: autovías aproximadas entre ciudades y pueblos, 3 ambulancias en bases y
> el resto fijas en la calle y 12 en ronda, que se mueven solas), pensadas para poder ejecutar sin Internet. Las carreteras no son reales.
> Los datos reales de OpenStreetMap se descargan con `scripts/descargar_osm.py` (necesita Internet). Las coordenadas de bases,
> hospitales y ambulancias del escenario son **aproximadas**: verificadlas. Los tiempos son **estimaciones** (velocidades medias por tipo de vía).

## Instalación y ejecución
Requisitos: Python 3.10+, `g++` y `make` (Linux/macOS/WSL; en Windows, MinGW o WSL).
```
pip install -r requirements.txt
python3 scripts/generar_demo.py     # (ya incluido) genera data/murcia_demo/grafo.graph
streamlit run app.py                # interfaz gráfica
python3 demo_consola.py             # demostración por consola
python3 -m pytest tests -q          # pruebas (pip install pytest)
```
El motor C++ se compila solo la primera vez (o con `make -C engine`). Si no hay `g++`, la aplicación usa automáticamente
el motor Python equivalente (más lento; el panel lateral indica cuál se está usando).

### Datos reales de OpenStreetMap
```
pip install osmnx
python3 scripts/descargar_osm.py murcia                  # crea data/murcia/ (varios minutos)
python3 scripts/descargar_osm.py otra --bbox N S E O     # cualquier otra zona de España
```
Cada escenario tiene tres datasets independientes: `grafo.graph` (calles), `region.json` (zonas, bases, hospitales) y `flotas/*.json` (ambulancias y su posición; varias flotas por región). Revisad `region.json` y `flotas/` con coordenadas reales y elegid escenario y flota en la barra lateral.
La API Overpass tiene límites de uso: descargad zonas grandes por partes. Añadir otra provincia = añadir otra carpeta en `data/`; el código no contiene coordenadas.

## Experimentación (T3.3 y T4 de la actividad)
El programa `engine/experimentos.cpp` (C++, reutiliza el mismo motor) ejecuta cuatro experimentos con semilla fija y un generador
pseudoaleatorio propio, de modo que **los resultados son idénticos en cualquier máquina** (solo cambian los milisegundos):
```
make experimentos                              # escenario demo (FICTICIO): solo para probar que todo funciona
make experimentos ESCENARIO=murcia N=2000      # con datos reales de OpenStreetMap (hay que descargarlos antes)
```
| Experimento | Pregunta |
|---|---|
| E1 Algoritmos | ¿Cuánto ahorra un Dijkstra inverso frente a k Dijkstra o k A* para obtener la ETA de k ambulancias? (verifica que dan el mismo resultado) |
| E2 Política | ¿Cuánto mejora asignar por tiempo desde la **posición actual** frente a asignar desde la **base** o por distancia en línea recta? |
| E3 Flota | ¿Cómo baja el tiempo de respuesta al aumentar las ambulancias disponibles? |
| E4 Robustez | ¿Cuánto empeora el servicio si se cortan calles al azar? |

Salida en `resultados/`: CSV, `experimentos.txt` y gráficas `e1…e4*.png`.
⚠️ Las cifras sobre `murcia_demo` NO son conclusiones: esa red es inventada. Las conclusiones de la memoria deben salir de los datos reales de OpenStreetMap.

## Uso de la interfaz
1. Clic en el mapa (o "Ir a una zona") para elegir un punto → **📞 Llamar al 112**.
2. Se muestra la ambulancia elegida, su ruta y la tabla de ETAs de todas (⏱ Rutas y tiempos).
3. **▶ Iniciar** (barra lateral) para ver moverse las ambulancias; las que patrullan se desplazan solas.
4. **📍 Mover al punto elegido** coloca manualmente una ambulancia y la vista previa muestra en vivo cuál sería la más rápida.
5. **✅ Finalizar intervención** deja la ambulancia disponible donde está. **🎲 4 simultáneas**, **🚧 Cortar vía** y el factor de tráfico prueban los casos especiales.

Colores: 🔴 emergencias · 🟢 disponible · 🟠 en camino · 🔵 ocupada (en intervención) · ⚫ fuera de servicio.

## Arquitectura
| Módulo | Responsabilidad |
|---|---|
| `engine/engine.cpp` | Motor de grafos y **Dijkstra** (C++), proceso persistente por stdin/stdout |
| `core/engine.py` | Envoltorio del motor C++ y motor Python equivalente |
| `core/graph_data.py`, `core/sistema.py`, `scripts/` | Carga de datos: calles, lugares y flotas (datasets separados) |
| `core/red.py` | Pesos de tiempo, factores de tráfico, cortes de vía |
| `core/flota.py` | Ambulancias, **bases operativas**, estados, ubicación independiente de la base |
| `core/dispatch.py` | **Emergencias**, selección de la más rápida, casos especiales |
| `core/simulation.py` | **Movimiento** por las carreteras y patrulla |
| `core/geo.py` | Geolocalización (distancias, interpolación) |
| `app.py` | **Interfaz** Streamlit + folium |

Explicación detallada del algoritmo: [`docs/dijkstra.md`](docs/dijkstra.md).

## Casos especiales contemplados (con pruebas en `tests/`)
Sin ambulancias disponibles (cola y reasignación automática) · ambulancia sin ruta posible · empate de tiempos (desempate determinista)
· varias emergencias simultáneas (asignación voraz global) · ambulancia ocupada o en camino no recibe otra asignación ·
ambulancia que cambia de ubicación mientras se calcula (se detecta y se recalcula) · ambulancia fuera de servicio ·
emergencia lejos de la carretera (acceso complicado: tiempo extra a 10 km/h) · vía cortada con rutas en curso (se recalculan).

## Limitaciones
- Sin tráfico en tiempo real: velocidades medias por tipo de vía y un factor global de congestión (estimaciones).
- La geometría de cada tramo se aproxima con un segmento recto entre sus extremos.
- La conexión con GPS real no está implementada (la posición se actualiza con `Flota.colocar(lat, lon)`, que es el punto de enganche).
- Sin semáforos ni giros prohibidos con coste.

## Guías
- [`docs/GUIA_PENDIENTE.md`](docs/GUIA_PENDIENTE.md): **paso a paso de lo que falta** (datos reales, coordenadas, experimentos, memoria, GitHub).
- [`docs/GUIA_REVISION.md`](docs/GUIA_REVISION.md): cómo revisar y defender el trabajo (orden de lectura, comprobaciones, preguntas de entrevista).
- [`docs/GUIA_GITHUB.md`](docs/GUIA_GITHUB.md): cómo subirlo a GitHub, incluido el dataset.
- [`data/murcia_demo/DATASET.md`](data/murcia_demo/DATASET.md): documentación del dataset (ficticio). Para el real: `python3 scripts/info_dataset.py murcia`.

> Datos reales: © colaboradores de OpenStreetMap (licencia ODbL).

## Entrega de la actividad (AED1)
Falta preparar: memoria en PDF (esqueleto en `memoria/memoria.md`), **documentación clara del uso de IA**, y la aportación de cada miembro de la pareja.
Fecha límite: 22 de diciembre.
