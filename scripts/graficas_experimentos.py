#!/usr/bin/env python3
"""Gráficas de los experimentos E1-E4 a partir de resultados/*.csv (generados por engine/experimentos).
Requiere matplotlib. Uso: python3 scripts/graficas_experimentos.py [carpeta_resultados]"""
import csv, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = sys.argv[1] if len(sys.argv) > 1 else "resultados"


def leer(nombre):
    with open(os.path.join(RES, nombre), encoding="utf-8") as f:
        return list(csv.DictReader(f))


# E1 ---------------------------------------------------------------
e1 = leer("e1_algoritmos.csv")
k = [int(r["k"]) for r in e1]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
for col, et in (("ms_inverso", "1 Dijkstra inverso"), ("ms_k_dijkstra", "k Dijkstra"), ("ms_k_astar", "k A*")):
    a1.plot(k, [float(r[col]) for r in e1], marker="o", label=et)
a1.set_xlabel("ambulancias (k)"); a1.set_ylabel("ms por emergencia"); a1.set_title("E1: tiempo de cálculo"); a1.legend(); a1.grid(alpha=.3)
for col, et in (("nodos_inverso", "1 Dijkstra inverso"), ("nodos_k_dijkstra", "k Dijkstra"), ("nodos_k_astar", "k A*")):
    a2.plot(k, [float(r[col]) for r in e1], marker="o", label=et)
a2.set_xlabel("ambulancias (k)"); a2.set_ylabel("nodos expandidos"); a2.set_title("E1: trabajo realizado"); a2.legend(); a2.grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(RES, "e1_algoritmos.png"), dpi=150)

# E2 ---------------------------------------------------------------
e2 = leer("e2_politicas.csv")
modos = list(dict.fromkeys(r["modo"] for r in e2))
fig, ejes = plt.subplots(1, len(modos), figsize=(5.5 * len(modos), 4), sharey=True, squeeze=False)
for ax, modo in zip(ejes[0], modos):
    filas = [r for r in e2 if r["modo"] == modo]
    etiquetas = [r["politica"].split(":")[0] for r in filas]
    media = [float(r["media_min"]) for r in filas]; p90 = [float(r["p90_min"]) for r in filas]
    x = range(len(filas))
    ax.bar([i - .2 for i in x], media, .4, label="media"); ax.bar([i + .2 for i in x], p90, .4, label="percentil 90")
    ax.set_xticks(list(x)); ax.set_xticklabels(etiquetas); ax.set_title(modo, fontsize=10)
    ax.grid(alpha=.3, axis="y")
ejes[0][0].set_ylabel("tiempo real de respuesta (min)"); ejes[0][0].legend()
ejes[0][0].set_ylim(0, 1.3 * max(float(r["p90_min"]) for r in e2))      # hueco para que la leyenda no tape barras
fig.suptitle("E2: política de asignación (A = menor tiempo por carretera, B = menor distancia en línea recta)", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(RES, "e2_politicas.png"), dpi=150)

# E3 ---------------------------------------------------------------
e3 = leer("e3_flota.csv")
k = [int(r["k"]) for r in e3]
fig, ax = plt.subplots(figsize=(6, 4))
ax.plot(k, [float(r["media_min"]) for r in e3], marker="o", label="media")
ax.plot(k, [float(r["p90_min"]) for r in e3], marker="s", label="percentil 90")
ax.set_xlabel("ambulancias disponibles"); ax.set_ylabel("tiempo de respuesta (min)"); ax.set_title("E3: tamaño de la flota")
ax.legend(); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(RES, "e3_flota.png"), dpi=150)

# E4 ---------------------------------------------------------------
e4 = leer("e4_cortes.csv")
p = [float(r["pct_cortado"]) for r in e4]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
a1.plot(p, [float(r["pct_atendibles"]) for r in e4], marker="o", color="tab:red")
a1.set_xlabel("% de calles cortadas"); a1.set_ylabel("% de emergencias atendibles"); a1.set_title("E4: cobertura"); a1.grid(alpha=.3)
a2.plot(p, [float(r["media_min"]) for r in e4], marker="o", label="media")
a2.plot(p, [float(r["p90_min"]) for r in e4], marker="s", label="percentil 90")
a2.set_xlabel("% de calles cortadas"); a2.set_ylabel("tiempo de respuesta (min)"); a2.set_title("E4: tiempo"); a2.legend(); a2.grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(RES, "e4_cortes.png"), dpi=150)
print("Gráficas generadas en", RES)
