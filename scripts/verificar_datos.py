#!/usr/bin/env python3
"""Valida las coordenadas de un escenario: zonas, bases, hospitales y ambulancias de todas las flotas.

Uso:  python3 scripts/verificar_datos.py [escenario]        (por defecto murcia_demo)

Detecta: latitud/longitud intercambiadas, puntos fuera de la red descargada, puntos a más de 300 m de una
carretera, ambulancias situadas en su base, bases inexistentes e identificadores duplicados.
Sale con código 1 si hay ERRORES (los AVISOS no impiden usar los datos pero conviene revisarlos).
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from core.geo import haversine_m
from core.red import Red
from core.sistema import DATOS, listar_flotas

UMBRAL_CARRETERA_M = 300.0
esc = sys.argv[1] if len(sys.argv) > 1 else "murcia_demo"
red = Red(os.path.join(DATOS, esc, "grafo.graph"))      # solo la red: no carga flotas (pueden tener errores)
g = red.g
bbox = (min(g.lat), max(g.lat), min(g.lon), max(g.lon))
region = json.load(open(os.path.join(DATOS, esc, "region.json"), encoding="utf-8"))
errores, avisos = [], []


def revisar(tipo, ident, lat, lon):
    etiqueta = f"{tipo} {ident} ({lat}, {lon})"
    if not (35.0 <= lat <= 44.5 and -10.0 <= lon <= 5.0):
        errores.append(f"{etiqueta}: fuera de España. ¿Latitud y longitud intercambiadas? (en Murcia: lat ≈ 38, lon ≈ -1)")
        return None
    m = 0.003
    if not (bbox[0] - m <= lat <= bbox[1] + m and bbox[2] - m <= lon <= bbox[3] + m):
        errores.append(f"{etiqueta}: fuera de la red descargada (lat {bbox[0]:.3f}…{bbox[1]:.3f}, lon {bbox[2]:.3f}…{bbox[3]:.3f})")
        return None
    d = red.snap(lat, lon).dist_m
    if d > UMBRAL_CARRETERA_M:
        avisos.append(f"{etiqueta}: a {d:.0f} m de la carretera más cercana (¿correcto?)")
    return d


print(f"Escenario {esc}: {region['nombre']}")
print(f"Red: {g.n:,} vértices, {g.m:,} arcos · cobertura lat {bbox[0]:.3f}…{bbox[1]:.3f}, lon {bbox[2]:.3f}…{bbox[3]:.3f}\n")

ids_base = set()
for tipo, clave in (("zona", "zonas"), ("base", "bases"), ("hospital", "hospitales")):
    for p in region.get(clave, []):
        ident = p.get("id", p["nombre"])
        if tipo == "base":
            if ident in ids_base:
                errores.append(f"base {ident}: identificador duplicado")
            ids_base.add(ident)
        revisar(tipo, ident, p["lat"], p["lon"])
    print(f"{clave:11}: {len(region.get(clave, []))}")

bases = {b["id"]: b for b in region.get("bases", [])}
for fid in listar_flotas(esc):
    flota = json.load(open(os.path.join(DATOS, esc, "flotas", fid + ".json"), encoding="utf-8"))
    vistos = set()
    for a in flota["ambulancias"]:
        if a["id"] in vistos:
            errores.append(f"flota {fid}: ambulancia {a['id']} duplicada")
        vistos.add(a["id"])
        if a["base"] not in bases:
            errores.append(f"flota {fid}: {a['id']} pertenece a la base inexistente '{a['base']}'")
        elif revisar(f"flota {fid} · ambulancia", a["id"], a["lat"], a["lon"]) is not None:
            b = bases[a["base"]]
            if not a.get("movimiento") and haversine_m(a["lat"], a["lon"], b["lat"], b["lon"]) < 300:   # las rondas se mueven
                avisos.append(f"flota {fid}: {a['id']} está a menos de 300 m de su base: el proyecto exige posiciones independientes de la base")
    print(f"flota {fid:10}: {len(flota['ambulancias'])} ambulancias")

print()
for a in avisos:
    print("AVISO :", a)
for e in errores:
    print("ERROR :", e)
print(f"\n{len(errores)} error(es), {len(avisos)} aviso(s)")
red.cerrar()
sys.exit(1 if errores else 0)
