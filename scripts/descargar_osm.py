#!/usr/bin/env python3
"""Descarga datos REALES de OpenStreetMap y crea un escenario en data/<nombre>/.

Uso:
    python3 scripts/descargar_osm.py murcia                       # bbox por defecto: Murcia y alrededores
    python3 scripts/descargar_osm.py otra --bbox N S E O          # cualquier otra zona (p. ej. otra provincia)

Requiere:  pip install osmnx      (necesita Internet; usa la API Overpass, con límites de uso:
           ver https://wiki.openstreetmap.org/wiki/Overpass_API#Limitations. Descargad zonas grandes por partes.)

Crea  data/<nombre>/grafo.graph  (dataset 1: calles) y, si no existen, copia de murcia_demo las plantillas
de data/<nombre>/region.json (dataset 2: zonas, bases, hospitales) y data/<nombre>/flotas/ (dataset 3: ambulancias).
Editadlas con coordenadas REALES; el campo "ficticio" pasa a false.
"""
import argparse, json, os, shutil
import osmnx as ox

CLASES = {"motorway": 0, "trunk": 1, "primary": 2, "secondary": 3, "tertiary": 4}
# Murcia y alrededores: Murcia, Espinardo, El Palmar, Alcantarilla, Molina, Santomera, Beniel, Torres de Cotillas
BBOX_MURCIA = (38.09, 37.92, -1.00, -1.28)    # norte, sur, este, oeste
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def clase(hw):
    if isinstance(hw, list):
        hw = hw[0]
    return CLASES.get(str(hw).replace("_link", ""), 5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nombre")
    ap.add_argument("--bbox", nargs=4, type=float, metavar=("N", "S", "E", "O"))
    a = ap.parse_args()
    n, s, e, o = a.bbox if a.bbox else BBOX_MURCIA
    print("Descargando red viaria de OpenStreetMap (puede tardar varios minutos)...")
    G = ox.graph_from_bbox((o, s, e, n), network_type="drive", simplify=True)   # osmnx>=2: (left,bottom,right,top)
    G = ox.routing.add_edge_speeds(G)                    # velocidad por tipo de vía si falta maxspeed
    G = ox.truncate.largest_component(G, strongly=True)  # componente fuertemente conexa
    nodos = list(G.nodes); idx = {x: i for i, x in enumerate(nodos)}
    carpeta = os.path.join(RAIZ, a.nombre); os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "grafo.graph"), "w") as f:
        f.write(f"{len(nodos)} {G.number_of_edges()}\n")
        for x in nodos:
            f.write(f"{G.nodes[x]['y']:.6f} {G.nodes[x]['x']:.6f}\n")
        for u, v, d in G.edges(data=True):
            f.write(f"{idx[u]} {idx[v]} {d['length']:.2f} {d['speed_kph']:.1f} {clase(d.get('highway'))}\n")
    destino_json = os.path.join(carpeta, "region.json")
    if not os.path.exists(destino_json):
        plantilla = json.load(open(os.path.join(RAIZ, "murcia_demo", "region.json"), encoding="utf-8"))
        plantilla["nombre"] = f"{a.nombre} (OpenStreetMap)"
        plantilla["ficticio"] = False
        plantilla["descripcion"] = "Red viaria real de OpenStreetMap. Revisad bases, hospitales y ambulancias."
        json.dump(plantilla, open(destino_json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    destino_flotas = os.path.join(carpeta, "flotas")
    if not os.path.exists(destino_flotas):
        shutil.copytree(os.path.join(RAIZ, "murcia_demo", "flotas"), destino_flotas)
    print(f"Escenario creado en {carpeta}: {len(nodos)} vértices, {G.number_of_edges()} arcos")


if __name__ == "__main__":
    main()
