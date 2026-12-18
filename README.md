# Asignación de ambulancias del 112 en Murcia

Proyecto didáctico: descarga la red de carreteras de Murcia, la guarda en un fichero de texto y, cuando entra una emergencia, calcula con Dijkstra implementado en C++ qué ambulancia llega antes desde su posición actual.

La red es un grafo dirigido y ponderado. Cada vértice representa un cruce (un nodo de OpenStreetMap); cada arco representa un tramo de vía con un sentido de circulación y su peso es el tiempo estimado de recorrido en segundos (`longitud / velocidad`). La clase `Grafo` guarda los arcos en listas de adyacencia. Una ambulancia puede estar a mitad de una calle, así que su posición es un par `(arco, t)` con `t` entre 0 y 1. Un único Dijkstra sobre el grafo invertido, lanzado desde la emergencia, da el tiempo de llegada de todas las ambulancias a la vez (ver [`docs/dijkstra.md`](docs/dijkstra.md)).

> Los escenarios incluidos en Git (`murcia_demo`, `espana_demo`) son redes **ficticias** para poder probar sin Internet; no sirven para sacar conclusiones. Los datos reales se descargan de OpenStreetMap (ver más abajo). Las bases y las posiciones de las ambulancias son hipotéticas y los tiempos son estimaciones, sin tráfico en tiempo real.

## Requisitos

- Linux, macOS o WSL con `g++` y `make`. En Windows nativo sirve MSYS2 (`g++` de `ucrt64`), ver la nota más abajo.
- Python 3.10 o superior y `pip`.
- Conexión a Internet para descargar los datos de OpenStreetMap.

## Instalación

Desde la carpeta del proyecto:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pytest "osmnx>=2.0"
make
```

`make` compila `engine/engine` (motor que usa la interfaz) y `engine/experimentos`.

**Windows sin `make`:** en PowerShell, con el entorno virtual activado (`.venv\Scripts\Activate.ps1`), pon `C:\msys64\ucrt64\bin` al principio del `PATH` y compila a mano:

```powershell
$env:Path = "C:\msys64\ucrt64\bin;" + $env:Path
g++ -std=c++17 -O2 -static engine/engine.cpp -o engine/engine.exe
g++ -std=c++17 -O2 -static engine/experimentos.cpp -o engine/experimentos.exe
```

## Descargar el mapa

Con el entorno virtual activado:

```bash
python3 scripts/descargar_osm.py murcia
python3 scripts/info_dataset.py murcia
```

Esto crea `data/murcia/` con tres ficheros independientes:

- `grafo.graph`: la red de conducción, en un formato de texto sencillo que lee el programa C++.
- `region.json`: zonas, bases operativas y hospitales.
- `flotas/*.json`: ambulancias y su posición.

`info_dataset.py` escribe `DATASET.md` con la procedencia, el tamaño y el SHA-256 del grafo. La descarga puede tardar varios minutos y la API Overpass tiene límites de uso; si falla, repítela más tarde o usa un área menor con `--bbox N S E O`.

`region.json` y `flotas/` se copian de la demo y sus coordenadas son aproximadas. Corrígelas a mano (latitud primero; en Murcia la longitud es negativa) y valida:

```bash
python3 scripts/verificar_datos.py murcia
```

El script comprueba que bases, hospitales y ambulancias están sobre la red descargada. Debe terminar con `0 error(es)`.

## Ejecutar los experimentos

```bash
make experimentos ESCENARIO=murcia N=2000
```

Usa un generador pseudoaleatorio propio con semilla fija (`SEMILLA=1` por defecto), así que los resultados son idénticos en cualquier máquina; solo cambian los milisegundos de E1. Sin `ESCENARIO` se usa la demo ficticia, solo para comprobar que todo funciona.

| Experimento | Pregunta |
|---|---|
| E1 | ¿Cuánto ahorra un Dijkstra inverso frente a k Dijkstra o k A\* para obtener la llegada de k ambulancias? |
| E2 | ¿Cuánto mejora asignar desde la posición actual frente a asignar desde la base o por distancia en línea recta? |
| E3 | ¿Cómo baja el tiempo de respuesta al aumentar las ambulancias disponibles? |
| E4 | ¿Cuánto empeora el servicio si se cortan calles al azar? |

La salida se guarda en `resultados/`: un CSV por experimento, `experimentos.txt` y las gráficas `e1…e4*.png`.

Sin `make` (Windows), con los ejecutables ya compilados:

```powershell
python scripts/exportar_bases.py murcia resultados/bases.txt
mkdir resultados -Force
.\engine\experimentos.exe data/murcia/grafo.graph resultados/bases.txt 2000 1 resultados
python scripts/graficas_experimentos.py resultados
```

## Ver las rutas en el navegador

Por defecto la interfaz abre `espana_demo`. Para usar los datos reales, cambia en `app.py` la línea `ESCENARIO = "espana_demo"` por `ESCENARIO = "murcia"` y ejecuta:

```bash
streamlit run app.py
```

Se abre en `http://localhost:8501`. Pincha un punto del mapa y pulsa **Registrar incidencia**: se dibuja el camino más corto de la ambulancia que llega antes, con su tiempo y su distancia. **Limpiar** reinicia el escenario. Si el puerto 8501 está ocupado, añade `--server.port 8502`. El motor C++ se compila solo la primera vez si hay `g++` en el `PATH`; si no, se usa un motor Python equivalente, más lento.

También hay una demostración por consola:

```bash
python3 demo_consola.py
```

## Pruebas

```bash
python3 -m pytest tests -q
```

## Estructura

- `engine/motor.hpp`: clase `Grafo`, listas de adyacencia, localización del tramo más cercano, Dijkstra inverso y A\*.
- `engine/engine.cpp`: proceso del motor que usa la interfaz (stdin/stdout).
- `engine/experimentos.cpp`: experimentos E1–E4.
- `core/`: envoltorio Python del motor, carga de datos, flota, despacho de emergencias y simulación.
- `app.py`: interfaz Streamlit con folium (Leaflet incluido en `static/`).
- `scripts/`: descarga de OpenStreetMap, datos ficticios, verificación y gráficas.
- `data/`: un escenario por carpeta (`grafo.graph`, `region.json`, `flotas/`, `DATASET.md`).
- `tests/`: pruebas automáticas.
- `docs/`: explicación del algoritmo y guías de trabajo.
- `memoria/`: borrador de la memoria.
- `Makefile`: compilación y tareas habituales.
