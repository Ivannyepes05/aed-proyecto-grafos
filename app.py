"""Despacho de ambulancias del 112 sobre un grafo de carreteras (Streamlit + folium).

Ejecutar:  streamlit run app.py
Interfaz mínima: se pincha un punto del mapa (se dibuja el camino más corto de la ambulancia que llega antes),
«Registrar incidencia» la envía y «Limpiar» vuelve al estado inicial. Toda la teoría de grafos está en core/ y engine/.
"""
import copy
import os
from collections import defaultdict

import folium
import streamlit as st
from streamlit_folium import st_folium

from core.geo import dentro
from core.models import DISPONIBLE, EN_CAMINO, OCUPADA, FUERA_SERVICIO, PENDIENTE
from core.sistema import Sistema, listar_escenarios

st.set_page_config(page_title="Despacho de ambulancias 112", layout="wide")

# Quita la barra superior de Streamlit (Deploy y menú de tres puntos) y reduce el margen superior.
st.markdown("<style>[data-testid='stToolbar'], [data-testid='stDeployButton'], [data-testid='stMainMenu'], "
            "#MainMenu, footer, [data-testid='stHeader'] {display: none !important;} "
            ".block-container {padding: .4rem .8rem 0 .8rem !important; max-width: 100% !important;} "
            "iframe[title='streamlit_folium.st_folium'] {height: calc(100vh - 92px) !important;} "
            "[data-stale='true'] {opacity: 1 !important; transition: none !important;}</style>",   # el último estilo evita el fundido mientras recalcula
            unsafe_allow_html=True)

# Leaflet se sirve desde static/ (ver .streamlit/config.toml): sin depender de CDNs externos, que pueden estar bloqueados.
folium.Map.default_js = [("leaflet", "/app/static/leaflet/leaflet.js")]
folium.Map.default_css = [("leaflet_css", "/app/static/leaflet/leaflet.css")]

# Carpeta de data/ que se muestra: variable de entorno ESCENARIO (la pone `./experimentos --mapa`); si no, 'murcia' si
# está descargado y, si no, la demo ficticia. Si no existe, se usa el primero disponible.
ESCENARIO = os.environ.get("ESCENARIO") or ("murcia" if os.path.exists("data/murcia/grafo.graph") else "murcia_demo")
CENTRO_DEFECTO = [40.0, -3.0]
COLOR = {DISPONIBLE: "#2e7d32", EN_CAMINO: "#ef6c00", OCUPADA: "#1565c0", FUERA_SERVICIO: "#757575"}
NOMBRE_ESTADO = {DISPONIBLE: "disponible", EN_CAMINO: "en camino", OCUPADA: "ocupada", FUERA_SERVICIO: "fuera de servicio"}
ESTILO_VIA = {0: ("#b71c1c", 4), 1: ("#e65100", 3.5), 2: ("#f9a825", 3), 3: ("#757575", 2)}


@st.cache_resource(show_spinner="Cargando la red de carreteras...")
def cargar_sistema(carpeta):
    return Sistema(carpeta)


def minutos(s):
    return "—" if s is None else f"{s / 60:.0f}"


def mapa_base(sis):
    """Parte fija del mapa: mapa de Internet, red de carreteras."""
    r, g = sis.region, sis.red.g
    m = folium.Map(location=r.get("centro", CENTRO_DEFECTO), zoom_start=r.get("zoom", 6), control_scale=True)
    m.get_root().html.add_child(folium.Element("<style>#map_div {height: 100vh !important;}</style>"))   # mapa a toda la altura del iframe
    if r.get("limite"):                                   # contorno de la zona en la que se puede pinchar
        folium.PolyLine(r["limite"], color="#0d47a1", weight=2, dash_array="6").add_to(m)
    max_clase = 3 if g.m > 100000 else 4                  # en redes grandes solo se dibujan las vías más importantes
    por_clase = defaultdict(list)
    for a in range(g.m):
        c = g.clase[a]
        if c >= max_clase or (g.rev[a] != -1 and g.rev[a] < a):
            continue                                      # solo vías principales; las de doble sentido una sola vez
        u, v = g.au[a], g.av[a]
        por_clase[c].append([[g.lat[u], g.lon[u]], [g.lat[v], g.lon[v]]])
    for c, lineas in sorted(por_clase.items(), reverse=True):
        color, peso = ESTILO_VIA[c]
        folium.PolyLine(lineas, color=color, weight=peso, opacity=.8, smooth_factor=1.0).add_to(m)
    return m


def capa_dinamica(sis, punto, preview):
    """Parte que cambia: rutas, ambulancias y punto elegido."""
    fg = folium.FeatureGroup(name="dinamico")
    d, f = sis.despacho, sis.flota
    for em in d.activas():
        if em.ruta:
            folium.PolyLine(em.ruta, color="#ef6c00", weight=5, opacity=.95,
                            tooltip=f"Ruta de {em.ambulancia_id} a la incidencia {em.id}").add_to(fg)
        folium.CircleMarker([em.snap_lat, em.snap_lon], radius=9, color="#000000", weight=2, fill=True,
                            fill_color="#d50000", fill_opacity=1, tooltip=f"Incidencia {em.id}").add_to(fg)
    mejor_id = None
    if preview:
        con_ruta = [x for x in preview[1] if x["eta_s"] is not None and x["ruta"]]
        for x in con_ruta[1:3]:                           # alternativas tenues: 2.ª y 3.ª más rápidas
            folium.PolyLine(x["ruta"], color="#9e9e9e", weight=3, dash_array="6", opacity=.8,
                            tooltip=f"Alternativa: {x['id']} · {minutos(x['eta_s'])} min").add_to(fg)
        if con_ruta:                                      # la principal: el camino más corto (Dijkstra)
            mejor_id = con_ruta[0]["id"]
            folium.PolyLine(con_ruta[0]["ruta"], color="#0d47a1", weight=6, opacity=.95,
                            tooltip=f"Camino más corto: {mejor_id} · {minutos(con_ruta[0]['eta_s'])} min · "
                                    f"{con_ruta[0]['dist_m'] / 1000:.1f} km").add_to(fg)
    for a in f.ambulancias.values():
        marcada = a.id == mejor_id
        folium.CircleMarker([a.snap_lat, a.snap_lon], radius=9 if marcada else 7, color="#ffeb3b" if marcada else "#ffffff",
                            weight=3, fill=True, fill_color=COLOR[a.estado], fill_opacity=1,
                            tooltip=f"{a.id} · {NOMBRE_ESTADO[a.estado]}").add_to(fg)
    if punto:
        folium.CircleMarker(list(punto), radius=6, color="#6a1b9a", weight=3, fill=True, fill_color="#ffffff",
                            fill_opacity=1, tooltip="Punto seleccionado").add_to(fg)
    return fg


# ------------------------------------------------------------------ página
escenarios = listar_escenarios()
if not escenarios:
    st.error("No hay escenarios en data/. Ejecutad: make descargar")
    st.stop()
sis = cargar_sistema(ESCENARIO if ESCENARIO in escenarios else next(iter(escenarios)))
d = sis.despacho

if "mapa_base" not in st.session_state:
    st.session_state.mapa_base = mapa_base(sis)
punto = st.session_state.get("punto")
preview = d.ranking(*punto) if punto else None

barra = st.container()        # barra de botones encima del mapa (se rellena más abajo); el mapa ocupa el resto de la pantalla

ret = st_folium(copy.deepcopy(st.session_state.mapa_base), feature_group_to_add=capa_dinamica(sis, punto, preview),
                key=f"mapa{st.session_state.get('version', 0)}", height=620, use_container_width=True, returned_objects=["last_clicked"]) or {}
click = ret.get("last_clicked")
if click and click != st.session_state.get("ultimo_click"):
    st.session_state.ultimo_click = click
    limite = sis.region.get("limite")
    fuera = bool(limite) and not dentro(click["lat"], click["lng"], limite)
    st.session_state.fuera = fuera
    st.session_state.punto = None if fuera else (click["lat"], click["lng"])
    st.rerun()

b1, b2, texto = barra.columns([2, 1, 7], vertical_alignment="center")
if b1.button("Registrar incidencia", type="primary", disabled=not punto, width="stretch"):
    d.crear_emergencia(*punto)
    st.session_state.pop("punto", None)               # el punto ya es una incidencia: se quita la vista previa
    st.rerun()
if b2.button("Limpiar", width="stretch"):
    sis.reiniciar()
    for k in ("punto", "ultimo_click", "fuera"):
        st.session_state.pop(k, None)
    st.session_state.version = st.session_state.get("version", 0) + 1   # mapa nuevo: olvida el ultimo clic
    st.rerun()

if st.session_state.get("fuera"):
    texto.write("Ese punto está fuera de la Región de Murcia: pincha dentro del contorno.")
elif punto:
    mejor = next((x for x in preview[1] if x["eta_s"] is not None), None)
    lejos = preview[0]                                  # punto sin carretera cerca: la ETA incluye ese tramo a 10 km/h
    aviso = (f" · incluye {lejos.dist_via_m / 1000:.1f} km sin carretera"
             if lejos.acceso_complicado else "")
    texto.write(f"Más cercana: **{mejor['id']}** · {minutos(mejor['eta_s'])} min · {mejor['dist_m'] / 1000:.1f} km{aviso}"
                if mejor else "Ninguna ambulancia puede llegar a ese punto.")
elif d.emergencias:
    ultima = d.emergencias[max(d.emergencias)]
    if ultima.estado == PENDIENTE:
        texto.write(f"Incidencia {ultima.id}: sin ambulancias disponibles (en cola).")
    else:
        texto.write(f"Incidencia {ultima.id}: **{ultima.ambulancia_id}** en camino · {minutos(ultima.eta_s)} min")
else:
    texto.write("Pincha un punto del mapa: se dibuja en azul el camino más corto de la ambulancia que llega antes.")
