# Cómo se aplica Dijkstra en este proyecto

Código: `engine/engine.cpp` (motor principal, C++) y `core/engine.py` (`PyEngine`, equivalente en Python que sirve de alternativa y de comprobación cruzada).

## 1. El grafo
- **Vértices**: intersecciones de la red viaria.
- **Arcos dirigidos**: tramos de vía. Una calle de doble sentido son **dos** arcos (u→v y v→u); una calle de sentido único, uno solo. Así se respetan los sentidos de circulación.
- **Peso**: tiempo estimado de recorrido en segundos: `longitud / velocidad × factor`. Sin tráfico en tiempo real, la velocidad es la media por tipo de vía (dato de OpenStreetMap o velocidad típica) y el factor (por defecto 1) modela congestión. **Son estimaciones**.
- **Representación**: listas de adyacencia (`radj[x]` = arcos que entran en x).

## 2. Una ambulancia no está en un vértice
Una ambulancia puede estar a mitad de una calle. Su posición es `(arco, t)`, con `t ∈ [0,1]` la fracción ya recorrida del arco. Para localizarla se **proyecta** su coordenada sobre el segmento más cercano de la red (`snap`), no sobre el vértice más cercano.

Desde `(b, t)` hay dos formas de entrar al grafo:
- seguir hacia delante hasta el final del arco: coste `(1 − t)·w(b)`, llegando al vértice `v`;
- dar la vuelta, **solo si existe el arco inverso** `rev(b)`: coste `t·w(rev(b))`, llegando al vértice `u`.

Lo mismo ocurre en la emergencia, que también está en `(arco, t)`.

## 3. Dijkstra inverso: una ejecución para todas las ambulancias
Se ejecuta **un único Dijkstra desde la emergencia sobre el grafo invertido** (se recorren los arcos al revés). Así `dist[x]` = tiempo mínimo para ir **desde x hasta la emergencia**, para todos los vértices x.

Inicialización (en lugar de un único origen con distancia 0, hay hasta dos etiquetas iniciales):
- `dist[u_e] = t_e · w(arco_e)` (se llega a `u` y se recorre parte del arco hasta la emergencia);
- `dist[v_e] = (1 − t_e) · w(rev(arco_e))` si existe el sentido contrario.

Después, Dijkstra estándar con cola de prioridad: sacar el vértice de menor distancia, relajar los arcos entrantes, `dist[y] = min(dist[y], dist[x] + w(y→x))`. Los pesos son no negativos, así que es correcto.

**ETA de cada ambulancia** = mínimo entre
`(1 − t)·w(b) + dist[v_b]` (hacia delante), `t·w(rev b) + dist[u_b]` (dar la vuelta) y, si comparte tramo con la emergencia y está antes que ella, `(t_e − t)·w(b)` (sin pasar por ningún vértice).

Con k ambulancias el coste es **O((V+E) log V)** y no k veces eso. El resultado es idéntico al de lanzar un Dijkstra hacia delante desde cada ambulancia: `tests/test_engine.py` lo comprueba contra una implementación independiente.

## 4. Reconstrucción de la ruta
Cada vértice guarda `sig[x]`, el arco que sale de x en el camino mínimo hacia la emergencia. Desde el vértice de salida de la ambulancia se siguen esos arcos hasta llegar a uno sin `sig` (el vértice de entrada a la emergencia). Se añaden los tramos parciales inicial y final.

## 5. Selección de la ambulancia
1. Solo participan las ambulancias en estado *disponible*.
2. Se elige la de **menor tiempo estimado**, no la de menor distancia.
3. Empates (diferencia ≤ 1 s): se elige la de ruta más corta y, si persiste, la de menor identificador. Se informa del empate.
4. Si ninguna tiene ruta (emergencia aislada por cortes), la emergencia queda en cola y se reasigna cuando cambie el grafo o haya una ambulancia libre.

## 6. Actualización del grafo
`FACTORS` (factor de tráfico por clase de vía) y `BLOCK` (corte de un arco) recalculan los pesos; las rutas en curso se recalculan desde la posición actual de cada ambulancia.

## 7. Varias emergencias a la vez
Asignación voraz global: se calcula la ETA de todas las parejas (ambulancia, emergencia) y se asigna siempre la pareja más rápida, repitiendo con las ambulancias restantes. No garantiza el óptimo global (eso sería un problema de asignación), pero es sencillo y razonable.
