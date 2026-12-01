# Guía de lo que falta por hacer (paso a paso)

Fecha límite: **martes 22 de diciembre** (todo el día; no lo dejéis para el último día). Orden recomendado: del 1 al 9. Cada paso dice cómo comprobar que está bien.

## Calendario sugerido
| Cuándo | Qué |
|---|---|
| 1–7 dic | Pasos 1–4: entorno, datos reales, coordenadas, ver la interfaz |
| 8–14 dic | Pasos 5–6: experimentos con datos reales y análisis |
| 15–19 dic | Pasos 7–8: memoria PDF y GitHub |
| 20–21 dic | Paso 9: repaso de entrevista, prueba desde cero, entrega |

## Paso 0 · Antes de nada (10 min)
- [ ] Confirmad que asististeis a la **clase de explicación del 24–26 de noviembre** (es obligatoria para hacer la actividad).
- [ ] Comentad el tema con vuestro profesor de prácticas (el PDF lo permite si hay dudas de viabilidad). Decidle: "asignación de ambulancias del 112 con Dijkstra sobre calles de Murcia, con experimentos de política de asignación, tamaño de flota y robustez".
- [ ] Decidid quién hace qué (el PDF exige que quede clara la aportación de cada uno): p. ej. uno lleva datos + experimentos y el otro app + memoria, **pero ambos debéis entender todo**.

## Paso 1 · Preparar el entorno (20 min)
Necesitáis Python 3.10+, `g++`, `make` y `git`. En Windows lo más fácil es **WSL** (Ubuntu): `sudo apt install build-essential python3-pip python3-venv git`.
```
python3 -m venv .venv && source .venv/bin/activate      # (Windows nativo: .venv\Scripts\activate)
pip install -r requirements.txt pytest matplotlib
python3 -m pytest tests -q                                # debe decir: 27 passed
```
✅ Si salen 27 passed, el entorno está bien.

## Paso 2 · Descargar los datos REALES de Murcia (30–60 min)
```
pip install "osmnx>=2.0"
python3 scripts/descargar_osm.py murcia        # tarda varios minutos; necesita Internet
python3 scripts/info_dataset.py murcia         # crea data/murcia/DATASET.md
ls -lh data/murcia/grafo.graph
```
✅ Debe crear `data/murcia/` con `grafo.graph`, `region.json` y `flotas/`. El grafo debería tener **decenas de miles de vértices**; si salen menos de unos pocos cientos, el área descargada es incorrecta.

**Este es el punto más probable de fallo** (yo no pude probarlo). Errores típicos:
| Síntoma | Causa probable | Solución |
|---|---|---|
| `ModuleNotFoundError: osmnx` | no instalado | `pip install "osmnx>=2.0"` |
| `AttributeError … 'routing'` o `… 'truncate'` | osmnx 1.x antiguo | `pip install -U "osmnx>=2.0"` |
| `TypeError … graph_from_bbox` | versión antigua (otra firma) | idem, actualizar a ≥ 2.0 |
| Timeout / error 429 / 504 de Overpass | servidor saturado o área grande | esperad y repetid; o reducid el área con `--bbox N S E O` |
| Se queda sin memoria | área demasiado grande | `--bbox` más pequeño |

Para reducir el área: `python3 scripts/descargar_osm.py murcia --bbox 38.08 37.94 -1.04 -1.25` (orden: **Norte Sur Este Oeste**; las longitudes de Murcia son negativas). Podéis obtener las coordenadas de un área en openstreetmap.org → **Exportar**.

Si el error no es ninguno de estos: pegadme **el comando, el error completo y el resultado de `pip show osmnx`**.

**Tamaño:** si `grafo.graph` pesa más de ~50 MB, mirad `docs/GUIA_GITHUB.md` §2 (GitHub rechaza >100 MB).

## Paso 3 · Corregir las coordenadas (45 min)
Los ficheros `data/murcia/region.json` (zonas, bases, hospitales) y `data/murcia/flotas/*.json` (ambulancias) se copiaron de la demo con coordenadas **aproximadas puestas de memoria y hospitales con nombres genéricos**. Hay que ponerlas bien:
1. Abrid Google Maps o openstreetmap.org, buscad el lugar, **clic derecho → copiar coordenadas** (en Google Maps, el primer elemento del menú).
2. Formato: `"lat": 37.98, "lon": -1.13` (**latitud primero**; en Murcia la longitud es **negativa**).
3. **Zonas**: Murcia, Espinardo, El Palmar, Alcantarilla, Molina de Segura, Santomera, Beniel, Las Torres de Cotillas (el centro de cada una).
4. **Hospitales**: poned los **reales** (nombre y coordenadas verificados). **Bases**: si no encontráis las bases oficiales de ambulancias, usad ubicaciones plausibles (hospitales, centros de salud) y **decidlo en la memoria**: "bases hipotéticas".
5. **Ambulancias** (`flotas/estandar.json`): repartidlas por la zona, **lejos de su base** (el proyecto exige posiciones independientes). Dejad algunas `ocupada` y `fuera_de_servicio` para probar esos casos.
6. Ajustad `"centro"`, `"zoom"` y, si hace falta, `"umbral_acceso_m"` (distancia a la carretera a partir de la cual se considera "acceso complicado"; 300 m por defecto) en `region.json`. Quitad el aviso: `"ficticio": false`.
7. **Validad** con el script:
```
python3 scripts/verificar_datos.py murcia
```
✅ Debe terminar con `0 error(es)`. Detecta latitud/longitud intercambiadas, puntos fuera de la red descargada, puntos a >300 m de una carretera, ambulancias en su base y bases inexistentes. Los avisos conviene revisarlos uno a uno.

Volved a ejecutar `python3 scripts/info_dataset.py murcia` para actualizar `DATASET.md`.

## Paso 4 · Ver la interfaz en el navegador (30 min)
```
streamlit run app.py
```
Elegid el escenario `murcia` en la barra lateral. **Nadie ha visto aún la interfaz en un navegador**, así que comprobad:
- [ ] El mapa se ve, con calles, bases (🏠), hospitales (🏥) y ambulancias (🚑 de colores).
- [ ] Clic en el mapa → punto 📍 → "📞 Llamar al 112" → ruta naranja y tabla de ETAs (pestaña ⏱).
- [ ] ▶ Iniciar: las ambulancias se mueven por las calles y llegan; "✅ Finalizar intervención" la deja libre donde está.
- [ ] "📍 Mover al punto elegido", "🚧 Cortar vía", "🎲 4 simultáneas", fuera de servicio, factor de tráfico.
- [ ] Cambiar de flota en la barra lateral.

Problemas habituales: **mapa en blanco** → marcad "Mapa base de Internet"; **va lento** con la red real → desmarcad "Dibujar todas las calles" (se dibujan solo las vías principales); el puerto 8501 ocupado → `streamlit run app.py --server.port 8502`.
📸 Haced **capturas de pantalla** para la memoria (una emergencia asignada, la tabla de ETAs, una ruta recalculada tras cortar una vía).
Si algo se ve mal, decidme qué y lo arreglo.

## Paso 5 · Ejecutar los experimentos con datos reales (30 min + espera)
```
make experimentos ESCENARIO=murcia N=2000
```
Genera en `resultados/`: `e1…e4_*.csv`, `experimentos.txt` y las gráficas `e1…e4_*.png`. Si va muy lento con la red real, bajad `N` (p. ej. 500) y decidlo en la memoria.
- [ ] Repetid con otra semilla (`SEMILLA=2`) y comprobad que las **conclusiones** no cambian (estabilidad).
- [ ] Repetid la misma orden y comprobad que los CSV E2–E4 salen **idénticos** (reproducibilidad).
- [ ] Opcional que sube nota: **segundo dataset** (otra ciudad) con `descargar_osm.py otra --bbox …` y `make experimentos ESCENARIO=otra`, para comparar el mismo algoritmo en distintos datos (el PDF lo valora expresamente).

⚠️ Los números de la demo ficticia **no valen**: no los copiéis a la memoria.

## Paso 6 · Analizar los resultados (2–3 h) — esto es lo que más pesa
Para cada experimento: qué se hizo, qué muestra la gráfica, por qué ocurre y qué implica.
| Exp. | Qué mirar | Preguntas a responder |
|---|---|---|
| E1 | tiempo y nodos expandidos al crecer k | ¿El Dijkstra inverso es constante en k? ¿Cuánto ahorra A* frente a Dijkstra? ¿Por qué a pesar de eso el inverso gana? (una búsqueda frente a k) |
| E2 | media y percentil 90 por política | ¿Cuánto peor es asignar desde la base (B)? ¿Y por distancia en línea recta (C)? ¿Cambia con ambulancias dispersas frente a cerca de su base? |
| E3 | curva tiempo–k | ¿Hay rendimientos decrecientes? ¿Cuántas ambulancias bastan para un objetivo de tiempo (p. ej. p90 < 10 min)? |
| E4 | % atendibles y tiempo al cortar calles | ¿A partir de qué % de cortes cae la cobertura? ¿Qué dice eso de la red? |
Trampas a mencionar: en E4 una emergencia sobre una calle cortada cuenta como no atendible; los tiempos son estimaciones (velocidades medias, no tráfico real); en E1 los milisegundos dependen de la máquina (indicadla); las ambulancias se colocan al azar sobre la red, no según datos reales.
**Escribid las conclusiones con vuestras palabras y con vuestros números.** Cualquier cifra de la memoria debe salir de vuestra ejecución.

## Paso 7 · La memoria en PDF (4–6 h)
Partid de `memoria/memoria.md`. Estructura (T1–T5 del PDF):
1. **Portada**: título, autores, grupo, asignatura, fecha, URL del repositorio y etiqueta `v1.0`.
2. **Objetivo (T1)**: problema real (112, tiempos de respuesta), por qué grafos, preguntas de investigación.
3. **Datasets (T2)**: los tres (calles, lugares, flotas), procedencia, tamaño, limpieza, limitaciones, **atribución © OpenStreetMap (ODbL)** y qué es hipotético (bases, posiciones).
4. **Modelo y algoritmos (T3.2)**: grafo dirigido ponderado, posiciones `(arco, t)`, Dijkstra inverso, A*, complejidad (usad `docs/dijkstra.md`, **reescrito con vuestras palabras**).
5. **Implementación y reproducibilidad (T3.1, T3.3)**: estructura, cómo ejecutar, semillas, tests, huella SHA-256.
6. **Experimentación y resultados (T4)**: E1–E4 con gráficas, tablas y análisis; capturas de la interfaz.
7. **Conclusiones**, **limitaciones** y trabajo futuro.
8. **Uso de la IA** (obligatorio, claro y honesto) — plantilla abajo.
9. **Aportación de cada miembro** — plantilla abajo.
10. **Referencias**: OpenStreetMap, osmnx, Dijkstra, A*…

**Plantilla de uso de IA** (adaptadla a lo que realmente hicisteis):
> Se ha usado **Claude (Anthropic)** como asistente. Los autores definieron el problema y los requisitos (prompts en el Anexo) y la IA generó el código base: motor de grafos en C++ (`engine/`), lógica de despacho y simulación en Python (`core/`), interfaz Streamlit, programa de experimentos, tests y documentación. Los autores [ejecutaron las pruebas / revisaron el código línea a línea / modificaron X / corrigieron Y / comprobaron los resultados de E1 contra …]. Limitaciones detectadas: [lista]. Los autores han comprendido y pueden explicar todos los algoritmos.

Anexo: pegad los prompts principales que usasteis. **No escribáis nada que no sea cierto** (por ejemplo, "revisamos todo" si no lo hicisteis): haced antes la revisión de `GUIA_REVISION.md`.

**Plantilla de aportaciones:**
| Tarea | Autor 1 | Autor 2 |
|---|---|---|
| Definición del problema y datasets | … | … |
| Motor C++ / revisión de algoritmos | … | … |
| Experimentos y análisis | … | … |
| Interfaz y simulación | … | … |
| Memoria | … | … |

**Generar el PDF**: escribid en Word o Google Docs y exportad a PDF; o Overleaf (LaTeX); o `pandoc memoria.md -o memoria.pdf` si lo tenéis instalado. Incluid las gráficas de `resultados/*.png`. Revisad que el PDF se ve bien (figuras, tablas, enlaces).

## Paso 8 · GitHub (1 h)
Seguid `docs/GUIA_GITHUB.md`: subir el repositorio con el dataset real y los resultados definitivos, probar un `git clone` desde cero, etiqueta `v1.0`. Subid **también** la memoria y el código al Aula Virtual (tarea del tema 4).

## Paso 9 · Preparar la entrevista (1–2 h)
- [ ] Cada uno explica en voz alta `docs/dijkstra.md` y responde las 10 preguntas de `GUIA_REVISION.md` §4.
- [ ] Intercambiad partes: cada uno explica lo que **no** programó/revisó.
- [ ] Ejercicios para comprobar que lo entendéis (hacedlos y ved qué pasa):
  1. Cambiad la velocidad de las vías secundarias en `data/murcia/grafo.graph` (o el factor de tráfico) y mirad si cambia la ambulancia elegida.
  2. Cambiad `tol_empate_s` en `core/dispatch.py` y provocad un empate.
  3. Quitad el `break` de parada anticipada en `adelante()` (`experimentos.cpp`) y comprobad por qué sigue dando el mismo resultado pero expande más nodos.
  4. Poned una ambulancia sobre una calle de un solo sentido y explicad por qué no puede dar la vuelta.

## Lista final (el día antes de entregar)
- [ ] 27 tests pasan y `verificar_datos.py murcia` da 0 errores
- [ ] Resultados finales generados con datos reales y subidos
- [ ] Memoria PDF con conclusiones propias, **IA documentada** y aportaciones claras
- [ ] Repositorio probado desde cero (`git clone` + `make experimentos`)
- [ ] Entregado en el Aula Virtual antes del 22 de diciembre

## Cómo pedirme ayuda
Pegadme: el **comando que ejecutasteis**, el **error completo**, vuestro sistema operativo y `python3 --version` / `pip show osmnx`. Si algo se ve mal en la interfaz, una captura y qué esperabais ver.
