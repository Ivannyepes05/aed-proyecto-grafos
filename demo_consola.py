#!/usr/bin/env python3
"""Demostración por consola (sin interfaz): una emergencia y la selección automática de la ambulancia más rápida.

    python3 demo_consola.py [escenario]        (por defecto: murcia_demo)
"""
import sys

from core.geo import haversine_m
from core.sistema import Sistema

escenario = sys.argv[1] if len(sys.argv) > 1 else "murcia_demo"
sis = Sistema(escenario)
d, f = sis.despacho, sis.flota
print(f"Escenario: {sis.region['nombre']}")
print(f"Motor de grafos: {sis.red.motor} · {sis.red.g.n} vértices · {sis.red.g.m} arcos dirigidos\n")

print("1) Ambulancias: la posición actual NO es la de su base")
print(f"   {'ID':4} {'estado':18} {'base':22} {'distancia a su base':>20}")
for a in f.ambulancias.values():
    b = f.bases[a.base_id]
    print(f"   {a.id:4} {a.estado:18} {b.nombre:22} {haversine_m(a.snap_lat, a.snap_lon, b.lat, b.lon) / 1000:17.1f} km")

zona = next((z for z in sis.region.get("zonas", []) if z["nombre"] == "Espinardo"), sis.region["zonas"][0])
print(f"\n2) Llamada al 112 desde {zona['nombre']} ({zona['lat']}, {zona['lon']})")
em, filas = d.ranking(zona["lat"], zona["lon"])
rect = min((a for a in f.disponibles()), key=lambda a: haversine_m(a.snap_lat, a.snap_lon, em.snap_lat, em.snap_lon))
print(f"   Punto localizado en el tramo {em.arco} (a {em.dist_via_m:.0f} m de la coordenada dada)\n")
print("3) Dijkstra desde la posición actual de cada ambulancia -> tiempo de llegada")
print(f"   {'Ambulancia':11} {'estado':18} {'ETA (min)':>10} {'ruta (km)':>10}  nota")
for x in filas:
    eta = "—" if x["eta_s"] is None else f"{x['eta_s'] / 60:.1f}"
    km = "—" if x["dist_m"] is None else f"{x['dist_m'] / 1000:.2f}"
    print(f"   {x['id']:11} {x['estado']:18} {eta:>10} {km:>10}  {x['nota']}")

emerg = d.crear_emergencia(zona["lat"], zona["lon"])
print(f"\n4) Asignación automática: {emerg.ambulancia_id} (ETA {emerg.eta_s / 60:.1f} min, {emerg.dist_ruta_m / 1000:.2f} km). "
      f"Estado -> {f.ambulancias[emerg.ambulancia_id].estado}")
print(f"   (La más cercana en LÍNEA RECTA era {rect.id}"
      + ("" if rect.id == emerg.ambulancia_id else " — pero no es la más rápida por la red viaria, que es el criterio") + ")")

print("\n5) Simulación del desplazamiento")
amb = f.ambulancias[emerg.ambulancia_id]
t = 0
while amb.estado == "en_camino":
    sis.sim.paso(10.0); t += 10
    if t % 60 == 0 and amb.estado == "en_camino":
        print(f"   t={t / 60:4.1f} min  {amb.id} en ({amb.snap_lat:.5f}, {amb.snap_lon:.5f})  ETA restante {amb.eta_s / 60:.1f} min")
print(f"   {amb.id} llegó a los ~{t / 60:.1f} min (ETA calculada {emerg.eta_s / 60:.1f} min) -> estado: {amb.estado}")
d.finalizar(emerg.id)
print(f"\n6) Intervención finalizada: {amb.id} vuelve a estar {amb.estado} en el lugar donde está (no regresa a su base).")
sis.cerrar()
