# Asignación de ambulancias del 112 en la Región de Murcia

Proyecto didáctico: descarga la red de carreteras de la Región de Murcia, la guarda en un fichero de texto y, cuando entra una emergencia, calcula con Dijkstra implementado en C++ qué ambulancia llega antes desde su posición actual.

La red es un grafo dirigido y ponderado. Cada vértice representa un cruce (un nodo de OpenStreetMap); cada arco representa un tramo de vía con un sentido de circulación y su peso es el tiempo estimado de recorrido en segundos (`longitud / velocidad`). La clase `Grafo` guarda los arcos en listas de adyacencia. Una ambulancia puede estar a mitad de una calle, así que su posición es un par `(arco, t)` con `t` entre 0 y 1. Un único Dijkstra sobre el grafo invertido, lanzado desde la emergencia, da el tiempo de llegada de todas las ambulancias a la vez (ver [`docs/dijkstra.md`](docs/dijkstra.md)).

> El mapa real de la Región de Murcia (`data/murcia`, de OpenStreetMap) viene incluido, así que no hace falta descargar nada para probar. `murcia_demo` es una red **ficticia** que usan las pruebas; no sirve para sacar conclusiones. Las posiciones de las ambulancias son hipotéticas y los tiempos son estimaciones, sin tráfico en tiempo real.

## Requisitos

- Linux, macOS o WSL con `g++` y `make`.
- Python 3.10 o superior y `pip`.
- Conexión a Internet para descargar los datos de OpenStreetMap.

En Windows nativo sirve MSYS2 (`g++` de `ucrt64` en el `PATH`) con `make` (`pacman -S make`); en ese caso usa `python` en lugar de `python3` (el `Makefile` ya lo hace).

## Instalación

Desde la carpeta del proyecto:

```bash
git clone https://github.com/Ivannyepes05/aed-proyecto-grafos
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
make
```

`make` compila el motor (`engine/engine`) y el programa de experimentos (`./experimentos`). En Windows el entorno se activa con `.venv\Scripts\Activate.ps1`.

## Descargar el mapa

Con el entorno virtual activado:

```bash
make descargar
```

Esto ejecuta `scripts/descargar_osm.py`, que obtiene la red de conducción de toda la Región de Murcia (solo dentro de su límite oficial), y `scripts/info_dataset.py`, que documenta el resultado. El escenario `data/murcia/` tiene tres ficheros independientes, que ya vienen en el repositorio; `make descargar` solo sirve para actualizar el mapa:

- `grafo.graph`: la red, en un formato de texto sencillo que lee el programa C++.
- `region.json`: centro del mapa, municipios y límite de la región.
- `flotas/*.json`: ambulancias y su posición (15 en la flota estándar y 6 en la reducida, repartidas por municipios).

La descarga de toda la región tarda unos 5 minutos (depende de lo ocupado que esté el servidor); la API Overpass tiene límites de uso, así que si falla conviene repetirla más tarde. OpenStreetMap cambia con el tiempo: para reproducir exactamente las mismas cifras usa el `grafo.graph` incluido y no ejecutes `make descargar`, que lo sobrescribe.

Si quieres comprobar que los datos son correctos (de forma opcional):

```bash
make verificar
```

Comprueba que los municipios y las ambulancias están dentro de la región y sobre la red descargada y termina con `0 error(es)` si todo está bien. Las coordenadas de municipios y ambulancias son aproximadas (latitud primero; en Murcia la longitud es negativa).

## Ejecutar los experimentos

Con los datos descargados:

```bash
./experimentos
```

o, equivalente, `make ejecutar`. Ejecuta cuatro experimentos y guarda los resultados en `resultados/`: un CSV por experimento y las gráficas `e1…e4*.png` (necesitan `matplotlib`, que ya está en `requirements.txt`).

| Experimento | Pregunta |
|---|---|
| E1 | ¿Cuánto ahorra un Dijkstra inverso frente a k Dijkstra o k A\* para obtener la llegada de k ambulancias? |
| E2 | ¿Cuánto mejora elegir la ambulancia por tiempo por carretera frente a elegirla por distancia en línea recta? |
| E3 | ¿Cómo baja el tiempo de respuesta al aumentar las ambulancias disponibles? |
| E4 | ¿Cuánto empeora el servicio si se cortan calles al azar? |

Opciones del programa:

```bash
./experimentos --escenario murcia --n 2000 --semilla 1
./experimentos --ayuda
```

- `--escenario`: carpeta de `data/` que se usa (por defecto `murcia`; si no está descargado, avisa y usa la demo ficticia `murcia_demo`).
- `--n`: número de escenarios aleatorios por experimento (por defecto 200, unos 3 minutos con la región entera).
- `--semilla`: semilla del generador aleatorio. Con la misma semilla los resultados son idénticos en cualquier máquina; solo cambian los milisegundos de E1.
- `--salida`: carpeta de resultados (por defecto `resultados`).
- `--sin-graficas`: no genera los PNG.

Con `make` se pasan como variables: `make ejecutar ESCENARIO=murcia N=2000 SEMILLA=2`.

## Ver el mapa en el navegador

Añade `--mapa` para abrir la página web:

```bash
./experimentos --mapa
```

o `make mapa`. Se abre en el navegador (`http://localhost:8501`) con el mapa a pantalla completa; Ctrl+C en la terminal para cerrarla. En el mapa solo aparecen las ambulancias, todas disponibles al arrancar. Pincha un punto dentro del contorno de la región (fuera no se admite) y pulsa **Registrar incidencia**: se dibuja el camino más corto de la ambulancia que llega antes, con su tiempo y su distancia. **Limpiar** reinicia el escenario. Con `--mapa` no se ejecutan los experimentos. Si el puerto 8501 está ocupado, cierra la otra aplicación de Streamlit.

El motor C++ de la web se compila con `make`; si no existe, la interfaz usa un motor Python equivalente, más lento.

## Pruebas

```bash
make test
```

## Estructura

- `engine/motor.hpp`: clase `Grafo`, listas de adyacencia, localización del tramo más cercano, Dijkstra inverso y A\*.
- `engine/engine.cpp`: proceso del motor que usa la interfaz (stdin/stdout).
- `engine/experimentos.cpp`: programa `./experimentos` con los experimentos E1–E4, `--mapa` y `--ayuda`.
- `core/`: envoltorio Python del motor, carga de datos, flota, despacho de emergencias y simulación.
- `app.py`: interfaz Streamlit con folium (Leaflet incluido en `static/`).
- `scripts/`: descarga de OpenStreetMap, datos ficticios, verificación y gráficas.
- `data/`: un escenario por carpeta (`grafo.graph`, `region.json`, `flotas/`, `DATASET.md`).
- `tests/`: pruebas automáticas.
- `docs/dijkstra.md`: explicación del algoritmo.
- `Makefile`: `make`, `descargar`, `verificar`, `ejecutar`, `mapa`, `test` y `clean`.
