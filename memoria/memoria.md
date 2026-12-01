# Memoria – Sistema inteligente de asignación de ambulancias del 112

**Autores:** (nombre 1 – aportación) / (nombre 2 – aportación)

## 1. Objetivo (T1)
Seleccionar automáticamente la ambulancia que llega antes a una emergencia, desde su posición actual. Utilidad práctica y actualidad.

## 2. Datos y justificación (T2)
OpenStreetMap (osmnx): red viaria dirigida, tipos de vía y velocidades. Escenario ficticio de demostración (indicar claramente). Limitaciones (sin tráfico real).

## 3. Modelo de grafo
Vértices, arcos dirigidos, pesos en segundos, posiciones (arco, t), grafo invertido. (Ver docs/dijkstra.md.)

## 4. Algoritmos (T3.2)
Dijkstra con cola de prioridad, O((V+E) log V). Dijkstra inverso: una ejecución para todas las ambulancias. Localización del tramo más cercano. Asignación voraz para varias emergencias.

## 5. Implementación y reproducibilidad (T3.1, T3.3)
Arquitectura, comandos, pruebas automáticas (C++ = Python = fuerza bruta), semillas fijas.

## 6. Experimentos y resultados (T4)
Ejecutar `make experimentos ESCENARIO=murcia N=2000` con los datos REALES y comentar cada gráfica con vuestras palabras:
- **E1** (`e1_algoritmos.png`): Dijkstra inverso vs k Dijkstra vs k A*: tiempo y nodos expandidos. Comprobación de que coinciden.
- **E2** (`e2_politicas.png`): asignar desde la posición actual (A) vs desde la base (B) vs línea recta (C). ¿Cuándo importa más?
- **E3** (`e3_flota.png`): rendimientos decrecientes al añadir ambulancias.
- **E4** (`e4_cortes.png`): robustez de la red ante cortes de vía.
Indicar semilla, N, máquina y fecha de la descarga de OpenStreetMap. Ideas extra: más escenarios (otra ciudad) para comparar el mismo algoritmo sobre distintos datasets.

## 7. Conclusiones
Con vuestras palabras, apoyadas en los datos.

## 8. Uso de la IA
Herramienta, qué se generó, qué se revisó/modificó y qué comprendéis de cada parte.

## 9. Limitaciones y trabajo futuro
Tráfico real, GPS, semáforos, asignación óptima global (problema de asignación), toda España.
