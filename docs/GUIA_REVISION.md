# Guía para revisar y entender el trabajo (≈ 1 hora)

Objetivo: que vosotros dos podáis **explicar y defender** cada parte (el PDF exige que entendáis todo lo generado con IA y los profesores pueden hacer entrevista).

## 1. Qué se ha hecho, frente a lo que pide el PDF
| El PDF pide | Dónde está | Estado |
|---|---|---|
| T1 Objetivo | `README.md`, `memoria/memoria.md` §1 | Planteado; **vosotros lo redactáis** en la memoria |
| T2 Dataset justificado | `data/murcia_demo/` (ficticio) + `scripts/descargar_osm.py` (real) + `scripts/info_dataset.py` | **El real hay que generarlo en vuestro PC** (ver §5) |
| T3.1 Descargar y preprocesar | `scripts/descargar_osm.py`, `scripts/generar_demo.py` | Descarga real **sin probar** (sin Internet aquí) |
| T3.2 Algoritmos en **C++** | `engine/motor.hpp` (Dijkstra, snap), `engine/experimentos.cpp` | Hecho y probado |
| T3.3 Visualizar y analizar | `app.py` (mapa), `scripts/graficas_experimentos.py` | Hecho; el **análisis** lo escribís vosotros |
| T4 Experimentar y concluir | `make experimentos` → E1…E4 | Ejecutable; **conclusiones con datos reales: vuestras** |
| T5 Memoria PDF + uso de IA | `memoria/memoria.md` (esqueleto) | **Pendiente (vuestro)** |
| Reproducible | semillas fijas, tests, huella SHA-256 del dataset | Hecho |
| Parejas, aportación de cada uno | — | **Pendiente (vuestro)** |

## 2. Orden de lectura recomendado
1. `README.md` (5 min): visión general y cómo se ejecuta.
2. `docs/dijkstra.md` (10 min): **la idea clave**: Dijkstra sobre el grafo invertido, posiciones `(arco, t)`, entrada a la red por dos lados.
3. `engine/motor.hpp` (15 min): `Grafo`, `snap()` (tramo más cercano) y `ruta()` (el Dijkstra). Es el núcleo en C++.
4. `core/dispatch.py` (10 min): cómo se elige la ambulancia, empates, colas, cambios durante el cálculo.
5. `core/simulation.py` y `core/flota.py` (5 min): movimiento por arcos, bases independientes de la posición.
6. `engine/experimentos.cpp` (10 min): qué mide cada experimento (E1–E4) y el generador aleatorio propio.
7. `app.py` (solo hojear): es solo presentación.

## 3. Comprobaciones paso a paso (que veáis que funciona)
```
pip install -r requirements.txt pytest matplotlib
python3 -m pytest tests -q            # debe decir: 22 passed
python3 demo_consola.py               # emergencia en Espinardo: tabla de ETAs y A04 elegida
streamlit run app.py                  # interfaz: clic en el mapa → "Llamar al 112" → ▶ Iniciar
make experimentos                     # resultados/ con CSV y gráficas e1…e4
```
Qué comprobar en la interfaz:
- Ambulancias grises = fuera de servicio, azul = ocupada, verde = disponible, naranja = en camino. **Ninguna** empieza en su base.
- Tras "Llamar al 112": una ruta naranja y la pestaña "⏱ Rutas y tiempos" con la tabla de ETAs (⭐ = elegida).
- "📍 Mover al punto elegido" y mirar cómo cambia la vista previa de la más rápida.
- "🚧 Cortar vía" sobre una ruta en curso: la ruta se recalcula.
- Probad un punto muy lejos de cualquier calle: aviso de "acceso complicado".

## 4. Preguntas que os pueden hacer (y la idea de la respuesta)
1. **¿Por qué un Dijkstra inverso?** Una sola ejecución desde la emergencia da el tiempo de *todas* las ambulancias; coste independiente de k (E1 lo demuestra).
2. **¿Cómo se trata una ambulancia a mitad de calle?** Posición `(arco, t)`; se entra a la red por el final del arco o, si hay sentido contrario, dando la vuelta por el inicio.
3. **¿Y calles de un solo sentido?** Solo existe el arco en un sentido (`rev = -1`); el motor no permite dar la vuelta.
4. **¿Qué complejidad tiene?** O((V+E) log V) con cola de prioridad binaria.
5. **¿Por qué no hay pesos negativos y por qué importa?** Dijkstra solo es correcto con pesos ≥ 0; los tiempos lo son.
6. **¿Cómo sabéis que es correcto?** Test que compara contra un Dijkstra hacia delante independiente (320 consultas) y E1 (diferencia ~1e-12 s).
7. **¿Por qué A*?** Heurística = distancia en línea recta / velocidad máxima: admisible; expande menos nodos que Dijkstra pero sigue haciendo una búsqueda por ambulancia.
8. **¿Qué pasa si hay empate?** Menor distancia de ruta, luego menor id (determinista).
9. **¿Cómo se simula varias emergencias?** Asignación voraz global (pareja más rápida primero). No es óptima global: sería un problema de asignación.
10. **¿Qué limitaciones tiene?** Tráfico estimado (velocidades medias + factor), geometría recta por tramo, sin semáforos, sin GPS real.

## 5. El dataset (importante)
El escenario está dividido en **tres conjuntos de datos independientes**: las calles (`grafo.graph`), los lugares fijos (`region.json`: zonas, bases, hospitales) y las flotas (`flotas/*.json`: ambulancias y su posición). Así se puede cambiar de ciudad o de flota sin tocar lo demás, y comparar escenarios (la interfaz tiene un selector de flota).

- **Lo que hay ahora** (`data/murcia_demo/`) es una red **FICTICIA** generada por `scripts/generar_demo.py` (determinista) para probar sin Internet. Está documentada en `DATASET.md` con su huella SHA-256. **No sirve para sacar conclusiones.**
- **El dataset real lo tenéis que generar vosotros** con acceso a Internet (yo no pude descargar OpenStreetMap):
  ```
  pip install osmnx
  python3 scripts/descargar_osm.py murcia          # unos minutos; crea data/murcia/
  python3 scripts/info_dataset.py murcia           # crea data/murcia/DATASET.md (estadísticas + SHA-256)
  ```
  Luego revisad `data/murcia/region.json` y `data/murcia/flotas/*.json`: las coordenadas de bases, zonas y ambulancias son **aproximadas** (están puestas de memoria) y los hospitales tienen nombres genéricos. Corregidlas con un mapa.
- Si `descargar_osm.py` da error por la versión de `osmnx`, es el punto más probable de fallo: pegadme el error.
- Atribución obligatoria de OpenStreetMap: **© colaboradores de OpenStreetMap (ODbL)**. Ya está en `DATASET.md`; ponedlo también en la memoria.

## 6. Qué NO está verificado (decidlo así en la memoria)
- Descarga real de OpenStreetMap (sin acceso desde donde trabajé).
- La interfaz está probada con pruebas automáticas y arrancando el servidor, **pero nadie la ha visto en un navegador**: mirad que mapa e iconos se vean bien.
- Coordenadas de bases/ambulancias/hospitales: aproximadas.
- Tiempos: estimaciones por tipo de vía, no tráfico real.

## 7. Checklist final
- [ ] Dataset real generado y `DATASET.md` actualizado
- [ ] `make experimentos ESCENARIO=murcia N=2000` ejecutado; gráficas revisadas
- [ ] Memoria PDF: objetivo, dataset justificado, algoritmos, experimentos, **conclusiones propias**, limitaciones
- [ ] **Uso de IA documentado** (qué se generó, qué se revisó, qué entendéis)
- [ ] Aportación de cada miembro clara
- [ ] Repositorio en GitHub probado desde cero (ver `GUIA_GITHUB.md`)
- [ ] Entrega en el Aula Virtual antes del **22 de diciembre**
