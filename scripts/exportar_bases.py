#!/usr/bin/env python3
"""Convierte las bases de data/<escenario>/region.json en un fichero 'lat lon' por línea (lo lee experimentos.cpp)."""
import json, os, sys

escenario = sys.argv[1] if len(sys.argv) > 1 else "murcia_demo"
salida = sys.argv[2] if len(sys.argv) > 2 else os.path.join("resultados", "bases.txt")
raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(raiz, "data", escenario, "region.json"), encoding="utf-8") as f:
    bases = json.load(f)["bases"]
os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
with open(salida, "w") as f:
    f.write("".join(f"{b['lat']} {b['lon']}\n" for b in bases))
print(f"{salida}: {len(bases)} bases")
