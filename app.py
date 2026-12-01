"""Centro de coordinación 112 – asignación inteligente de ambulancias mediante grafos (Streamlit + folium).

Ejecutar:  streamlit run app.py
La interfaz solo presenta datos: toda la teoría de grafos está en core/ y engine/ (ver docs/dijkstra.md).
"""
import random
from collections import defaultdict

import folium
import streamlit as st
from streamlit_folium import st_folium

from streamlit.errors import StreamlitInvalidLayoutContextError

from core.models import (DISPONIBLE, EN_CAMINO, OCUPADA, FUERA_SERVICIO, PENDIENTE, ASIGNADA, ATENDIENDO, FINALIZADA)
from core.sistema import Sistema, listar_escenarios, listar_flotas

st.set_page_config(page_title="Despacho de ambulancias 112", layout="wide")

COLOR = {DISPONIBLE: "#2e7d32", EN_CAMINO: "#ef6c00", OCUPADA: "#1565c0", FUERA_SERVICIO: "#757575"}
ETIQUETA = {DISPONIBLE: "Disponible", EN_CAMINO: "En camino", OCUPADA: "Ocupada",
            FUERA_SERVICIO: "Fuera de servicio"}
ETQ_EM = {PENDIENTE: "Pendiente (en cola)", ASIGNADA: "Ambulancia en camino", ATENDIENDO: "Atendiendo",
          FINALIZADA: "Finalizada"}
ESTILO_VIA = {0: ("#b71c1c", 4), 1: ("#e65100", 3.5), 2: ("#f9a825", 3), 3: ("#757575", 2),
              4: ("#9e9e9e", 1.2), 5: ("#bdbdbd", 0.8)}


# ------------------------------------------------------------------ sistema (un único motor por escenario)
@st.cache_resource(show_spinner="Cargando red viaria y motor de grafos...")
def cargar_sistema(carpeta, forzar_python):
    return Sistema(carpeta, forzar_python)


def refrescar():
    """Redibuja solo el panel (fragmento); si el script se está ejecutando completo, hace un rerun normal."""
    try:
        st.rerun(scope="fragment")
    except StreamlitInvalidLayoutContextError:
        st.rerun()


def minutos(s):
    return "—" if s is None else f"{s / 60:.1f}"


# ------------------------------------------------------------------ mapa
def mapa_base(sis, usar_tiles, dibujar_red):
    """Capa estática: bases, hospitales y (opcional) red viaria. Con mapa de Internet no hace falta dibujar las calles."""
    r, g = sis.region, sis.red.g
    m = folium.Map(location=r["centro"], zoom_start=r.get("zoom", 11), control_scale=True,
                   tiles="OpenStreetMap" if usar_tiles else None)
    if dibujar_red:
        por_clase = defaultdict(list)
        for a in range(g.m):
            c = g.clase[a]
            if c >= 4 or (g.rev[a] != -1 and g.rev[a] < a):
                continue                                # solo vías principales; doble sentido una sola vez
            u, v = g.au[a], g.av[a]
            por_clase[c].append([[g.lon[u], g.lat[u]], [g.lon[v], g.lat[v]]])
        for c, lineas in sorted(por_clase.items(), reverse=True):
            color, peso = ESTILO_VIA[c]
            folium.GeoJson({"type": "Feature", "properties": {},
                            "geometry": {"type": "MultiLineString", "coordinates": lineas}},
                           style_function=lambda _f, color=color, peso=peso: {"color": color, "weight": peso, "opacity": .8}
                           ).add_to(m)
    for b in sis.flota.bases.values():
        folium.CircleMarker([b.lat, b.lon], radius=6, color="#000000", weight=2, fill=True, fill_color="#9e9e9e",
                            fill_opacity=1, tooltip=f"Base: {b.nombre}").add_to(m)
    for h in sis.flota.hospitales.values():
        folium.CircleMarker([h.lat, h.lon], radius=6, color="#c62828", weight=3, fill=True, fill_color="#ffffff",
                            fill_opacity=1, tooltip=f"Hospital: {h.nombre}").add_to(m)
    return m


def capa_dinamica(sis, sel_amb, punto, preview):
    fg = folium.FeatureGroup(name="dinamico")
    d, f, g = sis.despacho, sis.flota, sis.red.g
    for a in sorted(sis.red.bloqueado):
        u, v = g.au[a], g.av[a]
        folium.PolyLine([[g.lat[u], g.lon[u]], [g.lat[v], g.lon[v]]], color="#d50000", weight=5, dash_array="6",
                        tooltip="Vía cortada").add_to(fg)
    for em in d.activas():
        if em.ruta:
            resaltada = em.ambulancia_id == sel_amb
            folium.PolyLine(em.ruta, color="#ef6c00" if resaltada else "#ffb74d", weight=6 if resaltada else 4,
                            opacity=.95, tooltip=f"Ruta de {em.ambulancia_id} a la emergencia {em.id}").add_to(fg)
        folium.CircleMarker([em.snap_lat, em.snap_lon], radius=9, color="#000000", weight=2, fill=True,
                            fill_color="#d50000", fill_opacity=1,
                            tooltip=f"Emergencia {em.id}: {ETQ_EM[em.estado]}"
                                    + (" (acceso complicado)" if em.acceso_complicado else "")).add_to(fg)
        if em.acceso_complicado:
            folium.PolyLine([[em.lat, em.lon], [em.snap_lat, em.snap_lon]], color="#d50000", weight=2,
                            dash_array="3").add_to(fg)
    if preview:
        _, filas = preview
        mejor = next((x for x in filas if x["eta_s"] is not None), None)
        if mejor:
            folium.PolyLine(mejor["ruta"], color="#6a1b9a", weight=4, dash_array="8", opacity=.9,
                            tooltip=f"Vista previa: {mejor['id']} ({minutos(mejor['eta_s'])} min)").add_to(fg)
    for a in f.ambulancias.values():
        sel = a.id == sel_amb
        folium.CircleMarker([a.snap_lat, a.snap_lon], radius=9 if sel else 7, color="#ffeb3b" if sel else "#ffffff",
                            weight=3, fill=True, fill_color=COLOR[a.estado], fill_opacity=1,
                            tooltip=(f"{a.id} · {ETIQUETA[a.estado]} · base {a.base_id}"
                                     + (f" · ETA {minutos(a.eta_s)} min" if a.eta_s is not None else ""))).add_to(fg)
    if punto:
        folium.CircleMarker(list(punto), radius=6, color="#6a1b9a", weight=3, fill=True, fill_color="#ffffff",
                            fill_opacity=1, tooltip="Punto seleccionado").add_to(fg)
    return fg


# ------------------------------------------------------------------ app
escenarios = listar_escenarios()
if not escenarios:
    st.error("No hay escenarios en data/. Ejecutad: python3 scripts/generar_demo.py")
    st.stop()

with st.sidebar:
    st.header("Despacho 112")
    carpeta = st.selectbox("Escenario", list(escenarios), format_func=lambda k: escenarios[k])
    forzar_py = st.checkbox("Forzar motor Python (sin C++)", value=False)
    sis = cargar_sistema(carpeta, forzar_py)
    flotas = listar_flotas(carpeta)
    flota_sel = st.selectbox("Flota (dataset de ambulancias)", list(flotas), format_func=lambda k: flotas[k],
                             index=list(flotas).index(sis.flota_id), key=f"flota_{carpeta}")
    if flota_sel != sis.flota_id:
        sis.cambiar_flota(flota_sel)
        for k in ("punto", "ultimo_click", "em_sel", "amb_sel", "amb_base"):
            st.session_state.pop(k, None)
        st.session_state.sim_activa = False
    st.caption(f"Motor de grafos: **{sis.red.motor}** · {sis.red.g.n:,} vértices · {sis.red.g.m:,} arcos")
    if sis.region.get("ficticio"):
        st.warning("Escenario de demostración ficticio: las carreteras no son reales.")
    st.divider()
    st.subheader("Simulación")
    if "sim_activa" not in st.session_state:
        st.session_state.sim_activa = False
    c1, c2 = st.columns(2)
    if c1.button("Iniciar", width="stretch", disabled=st.session_state.sim_activa):
        st.session_state.sim_activa = True; st.rerun()
    if c2.button("Detener", width="stretch", disabled=not st.session_state.sim_activa):
        st.session_state.sim_activa = False; st.rerun()
    vel = st.select_slider("Velocidad (segundos simulados por segundo real)", [1, 5, 10, 30, 60], value=10)
    trafico = st.slider("Factor de tráfico (×tiempo en todas las vías)", 1.0, 2.5, 1.0, 0.1,
                        help="Estimación: no hay tráfico en tiempo real. Multiplica los tiempos de todas las vías.")
    if abs(trafico - sis.red.factor[0]) > 1e-9:
        sis.red.set_factores([trafico] * 6)
        sis.despacho.recalcular_rutas_activas()
    usar_tiles = st.checkbox("Mapa base de Internet (OpenStreetMap)", value=not sis.region.get("ficticio"),
                             help="Sin Internet se dibuja solo la red viaria.")
    dibujar_todo = st.checkbox("Dibujar red viaria principal", value=not usar_tiles,
                               help="Con el mapa de Internet no hace falta. Desactivado, el mapa va más fluido.")
    if st.button("Reiniciar escenario", width="stretch"):
        sis.reiniciar()
        for k in ("punto", "ultimo_click", "em_sel", "amb_sel"):
            st.session_state.pop(k, None)
        st.session_state.sim_activa = False
        st.rerun()
    st.divider()
    st.markdown("**Leyenda**")
    st.caption("Ambulancias: verde disponible, naranja en camino, azul ocupada, gris fuera de servicio. "
               "Rojo: emergencia. Círculo negro: base. Círculo blanco con borde rojo: hospital. Morado: punto elegido.")

clave_mapa = (carpeta, usar_tiles, dibujar_todo, forzar_py)
if st.session_state.get("clave_mapa") != clave_mapa:
    st.session_state.mapa_base = mapa_base(sis, usar_tiles, dibujar_todo)
    st.session_state.clave_mapa = clave_mapa

st.title("Despacho de ambulancias 112")
st.caption("Haz clic en el mapa para elegir el punto de la emergencia. Se calcula con Dijkstra el tiempo de llegada de cada "
           "ambulancia desde su posición actual y se envía la más rápida.")


@st.fragment(run_every=1.0 if st.session_state.sim_activa else None)
def panel():
    d, f = sis.despacho, sis.flota
    if st.session_state.sim_activa:
        sis.sim.paso(float(vel))
        d.asignar_pendientes()
    amb_ids = list(f.ambulancias)
    sel_amb = st.session_state.get("amb_sel", amb_ids[0])
    punto = st.session_state.get("punto")
    preview = d.ranking(*punto) if punto else None

    col_mapa, col_panel = st.columns([3, 2], gap="medium")
    with col_mapa:
        ret = st_folium(st.session_state.mapa_base, feature_group_to_add=capa_dinamica(sis, sel_amb, punto, preview),
                        key="mapa", height=640, use_container_width=True, returned_objects=["last_clicked"])
        click = (ret or {}).get("last_clicked")
        if click and click != st.session_state.get("ultimo_click"):
            st.session_state.ultimo_click = click
            st.session_state.punto = (click["lat"], click["lng"])
            refrescar()
        e = f.resumen_estados()
        st.caption(f"Disponibles: {e[DISPONIBLE]} · En camino: {e[EN_CAMINO]} · Ocupadas: {e[OCUPADA]} · "
                   f"Fuera de servicio: {e[FUERA_SERVICIO]} · Reloj de simulación: {sis.sim.reloj_s / 60:.1f} min")

    with col_panel:
        zonas = {z["nombre"]: z for z in sis.region.get("zonas", [])}
        c1, c2 = st.columns([2, 1])
        zona = c1.selectbox("Ir a una zona", ["—"] + list(zonas), label_visibility="collapsed")
        if c2.button("Elegir punto", width="stretch", disabled=zona == "—"):
            st.session_state.punto = (zonas[zona]["lat"], zonas[zona]["lon"])
            refrescar()
        if punto:
            st.info(f"Punto: **{punto[0]:.5f}, {punto[1]:.5f}**")
        else:
            st.info("Haz clic en el mapa para elegir un punto.")
        b = st.columns(3)
        if b[0].button("Registrar emergencia", type="primary", width="stretch", disabled=not punto):
            d.crear_emergencia(*punto); refrescar()
        if b[1].button("4 simultáneas", width="stretch",
                       help="Crea 4 emergencias a la vez en puntos aleatorios de la red y las asigna de forma global."):
            g, rng = sis.red.g, random.Random(len(d.emergencias) + 1)
            pts = []
            for _ in range(4):
                a = rng.randrange(g.m); pts.append(g.punto(a, rng.random()))
            d.asignar_lote([d.crear_emergencia(la, lo, asignar=False) for la, lo in pts]); refrescar()
        if b[2].button("Cortar vía", width="stretch", disabled=not punto,
                       help="Corta la vía más cercana al punto (ambos sentidos) y recalcula las rutas afectadas."):
            s = sis.red.snap(*punto)
            sis.red.cortar_via(s.arco); d.log("Vía cortada"); d.recalcular_rutas_activas(); refrescar()
        if sis.red.bloqueado and st.button("Reabrir todas las vías", width="stretch"):
            sis.red.abrir_todas(); d.log("Vías reabiertas"); d.asignar_pendientes(); refrescar()

        t1, t2, t3, t4, t5 = st.tabs(["Ambulancias", "Emergencias", "Rutas y tiempos", "Bases", "Registro"])

        with t1:
            filas = [{"ID": a.id, "Estado": ETIQUETA[a.estado], "Base ref.": a.base_id, "Lat": round(a.snap_lat, 5),
                      "Lon": round(a.snap_lon, 5), "Tramo": a.arco, "Vel. est. (km/h)": a.vel_kmh,
                      "ETA (min)": minutos(a.eta_s), "Patrulla": "sí" if a.patrulla else ""} for a in f.ambulancias.values()]
            st.dataframe(filas, hide_index=True, width="stretch")
            sel = st.selectbox("Ambulancia seleccionada", amb_ids, index=amb_ids.index(sel_amb), key="amb_sel")
            a = f.ambulancias[sel]
            st.caption(f"{ETIQUETA[a.estado]} · base de referencia **{f.bases[a.base_id].nombre}** · "
                       f"posición actual ({a.snap_lat:.5f}, {a.snap_lon:.5f})")
            m = st.columns(2)
            if m[0].button("Mover al punto elegido", width="stretch", disabled=not punto or a.estado == OCUPADA,
                           help="Modificación manual de la posición (se localiza el tramo más cercano)."):
                f.colocar(a, *punto)
                d.log(f"{a.id} movida manualmente a ({punto[0]:.5f}, {punto[1]:.5f})")
                d.recalcular_ruta(a); refrescar()
            if m[1].button("Patrulla " + ("OFF" if a.patrulla else "ON"), width="stretch",
                           disabled=a.estado in (OCUPADA, FUERA_SERVICIO)):
                (sis.sim.detener_patrulla if a.patrulla else sis.sim.iniciar_patrulla)(a.id)
                refrescar()
            m2 = st.columns(2)
            if a.estado == FUERA_SERVICIO:
                if m2[0].button("Reincorporar al servicio", width="stretch"):
                    f.fuera_de_servicio(a.id, False); d.asignar_pendientes(); refrescar()
            elif a.estado != EN_CAMINO:
                if m2[0].button("Poner fuera de servicio", width="stretch"):
                    f.fuera_de_servicio(a.id); refrescar()

        with t2:
            ems = sorted(d.emergencias.values(), key=lambda x: -x.id)
            if not ems:
                st.caption("Sin emergencias todavía.")
            for em in ems:
                with st.container(border=True):
                    st.markdown(f"**Emergencia {em.id}** · {ETQ_EM[em.estado]}"
                                + (f" · **{em.ambulancia_id}** · ETA {minutos(em.eta_s)} min" if em.ambulancia_id else ""))
                    if em.acceso_complicado:
                        st.warning(f"Acceso complicado: {em.dist_via_m:.0f} m hasta la carretera más cercana")
                    if em.nota:
                        st.caption(em.nota)
                    if em.estado != FINALIZADA and st.button("Finalizar intervención" if em.ambulancia_id else "Cancelar",
                                                             key=f"fin{em.id}"):
                        d.finalizar(em.id); refrescar()

        with t3:
            st.markdown("**Vista previa del punto elegido** (cambia en vivo al mover ambulancias)")
            if preview:
                st.dataframe([{"Ambulancia": x["id"], "Estado": ETIQUETA[x["estado"]], "ETA (min)": minutos(x["eta_s"]),
                               "Ruta (km)": None if x["dist_m"] is None else round(x["dist_m"] / 1000, 2), "Nota": x["nota"]}
                              for x in preview[1]], hide_index=True, width="stretch")
            else:
                st.caption("Elige un punto en el mapa.")
            if d.emergencias:
                st.markdown("**Cálculo de la última emergencia asignada**")
                ids = sorted(d.emergencias, reverse=True)
                eid = st.selectbox("Emergencia", ids, format_func=lambda i: f"Emergencia {i} · {ETQ_EM[d.emergencias[i].estado]}")
                em = d.emergencias[eid]
                if em.candidatos:
                    st.dataframe([{"Ambulancia": x["id"], "ETA (min)": minutos(x["eta_s"]),
                                   "Ruta (km)": None if x["dist_m"] is None else round(x["dist_m"] / 1000, 2),
                                   "Elegida": "sí" if x["id"] == em.ambulancia_id else "", "Nota": x["nota"]}
                                  for x in sorted(em.candidatos, key=lambda x: (x["eta_s"] is None, x["eta_s"] or 0))],
                                 hide_index=True, width="stretch")

        with t4:
            for base in f.bases.values():
                propias = f.ambulancias_de_base(base.id)
                st.markdown(f"**{base.nombre}** ({base.lat:.4f}, {base.lon:.4f})")
                st.caption(", ".join(f"{a.id} ({a.estado})" for a in propias) or "sin ambulancias")
            st.markdown("---")
            amb_mov = st.selectbox("Reasignar ambulancia a otra base (no la mueve)", amb_ids, key="amb_base")
            nueva = st.selectbox("Nueva base", list(f.bases), format_func=lambda i: f.bases[i].nombre, key="nueva_base")
            if st.button("Reasignar base"):
                f.asignar_a_base(amb_mov, nueva); refrescar()

        with t5:
            for t_, txt in reversed(d.eventos[-40:]):
                st.text(f"[{t_ / 60:6.1f} min] {txt}")


panel()
