"""Gestión de emergencias y selección de la ambulancia que llega antes.

GRAFOS: para cada emergencia se ejecuta Dijkstra (grafo invertido, ver engine/engine.cpp) y se obtiene el
tiempo mínimo de llegada de TODAS las ambulancias DESDE SU POSICIÓN ACTUAL (nunca desde su base).
El criterio de selección es el menor tiempo estimado, no la menor distancia.
"""
import math

from .engine import Pos
from .models import (Emergencia, DISPONIBLE, EN_CAMINO, OCUPADA, FUERA_SERVICIO,
                     PENDIENTE, ASIGNADA, ATENDIENDO, FINALIZADA)

INF = math.inf


class Despacho:
    def __init__(self, red, flota, umbral_acceso_m=150.0, vel_fuera_via_kmh=10.0, tol_empate_s=1.0):
        self.red, self.flota = red, flota
        self.umbral_acceso_m = umbral_acceso_m          # a más distancia de la carretera: acceso complicado
        self.vel_fuera_via_kmh = vel_fuera_via_kmh      # velocidad estimada fuera de la red viaria
        self.tol_empate_s = tol_empate_s
        self.emergencias = {}
        self._sig = 1
        self.reloj_s = 0.0
        self.eventos = []                               # (reloj_s, texto)
        self._hook_tras_calculo = None                  # solo para pruebas (simula cambios durante el cálculo)

    def log(self, texto):
        self.eventos.append((self.reloj_s, texto))

    # ------------------------------------------------------------------ emergencias
    def crear_emergencia(self, lat, lon, descripcion="Llamada al 112", asignar=True):
        """Simula una llamada al 112: obtiene coordenadas, localiza el tramo más cercano y (opcional) asigna."""
        s = self.red.snap(lat, lon)
        compl = s.dist_m > self.umbral_acceso_m
        em = Emergencia(id=self._sig, lat=lat, lon=lon, arco=s.arco, t=s.t, snap_lat=s.lat, snap_lon=s.lon,
                        dist_via_m=s.dist_m, acceso_complicado=compl, descripcion=descripcion, creada_s=self.reloj_s)
        self._sig += 1
        self.emergencias[em.id] = em
        self.log(f"📞 Llamada 112 #{em.id} en ({lat:.5f}, {lon:.5f})"
                 + (f" — ACCESO COMPLICADO: {s.dist_m:.0f} m hasta la carretera" if compl else ""))
        if asignar:
            self.asignar(em)
        return em

    def pendientes(self):
        return sorted((e for e in self.emergencias.values() if e.estado == PENDIENTE), key=lambda e: e.id)

    def activas(self):
        return [e for e in self.emergencias.values() if e.estado != FINALIZADA]

    def _extra_acceso_s(self, em):
        """Tiempo extra estimado para recorrer el tramo sin carretera hasta el punto exacto de la emergencia."""
        return em.dist_via_m / (self.vel_fuera_via_kmh / 3.6) if em.acceso_complicado else 0.0

    # ------------------------------------------------------------------ rutas
    def construir_ruta(self, origen: Pos, destino: Pos, R):
        """Convierte el resultado del motor en segmentos recorribles [(arco,t0,t1)], polilínea y longitud."""
        g = self.red.g
        if R.directo >= 0:                                  # misma calle: sin pasar por vértices
            a = R.directo
            segs = [(a, origen.t if a == origen.arco else 1 - origen.t, destino.t if a == destino.arco else 1 - destino.t)]
        else:
            b = origen.arco
            segs = [(b, origen.t, 1.0)] if R.salida == g.av[b] else [(g.rev[b], 1 - origen.t, 1.0)]
            segs += [(a, 0.0, 1.0) for a in R.arcos]
            entrada = g.av[R.arcos[-1]] if R.arcos else R.salida
            ta = destino.arco
            segs.append((ta, 0.0, destino.t) if entrada == g.au[ta] else (g.rev[ta], 0.0, 1 - destino.t))
        pts = [g.punto(segs[0][0], segs[0][1])] + [g.punto(a, t1) for a, _, t1 in segs]
        largo = sum(abs(t1 - t0) * g.length[a] for a, t0, t1 in segs)
        return segs, pts, largo

    def _calcular(self, em, ambulancias):
        res = self.red.route(Pos(em.arco, em.t), [(a.id, self.flota.pos(a)) for a in ambulancias])
        if self._hook_tras_calculo:
            self._hook_tras_calculo()
        return res

    def _tabla(self, em, res):
        """Filas para la interfaz: una por ambulancia, con el motivo si no puede acudir."""
        filas = []
        extra = self._extra_acceso_s(em)
        for a in self.flota.ambulancias.values():
            f = {"id": a.id, "estado": a.estado, "eta_s": None, "dist_m": None, "nota": "", "ruta": None, "segs": None}
            R = res.get(a.id)
            if a.estado == FUERA_SERVICIO:
                f["nota"] = "fuera de servicio"
            elif a.estado in (EN_CAMINO, OCUPADA) and R is None:
                f["nota"] = "ocupada: no puede recibir otra asignación"
            elif R is None and a.estado == DISPONIBLE:
                f["nota"] = "cambió de ubicación durante el cálculo"
            elif R is not None and not R.alcanzable:
                f["nota"] = "sin ruta posible"
            elif R is not None:
                segs, pts, largo = self.construir_ruta(self.flota.pos(a), Pos(em.arco, em.t), R)
                f.update(eta_s=R.eta_s + extra, dist_m=largo, ruta=pts, segs=segs)
            filas.append(f)
        return filas

    def ranking(self, lat, lon):
        """Vista previa (no asigna nada): ETA de cada ambulancia disponible a un punto cualquiera."""
        s = self.red.snap(lat, lon)
        em = Emergencia(id=0, lat=lat, lon=lon, arco=s.arco, t=s.t, snap_lat=s.lat, snap_lon=s.lon,
                        dist_via_m=s.dist_m, acceso_complicado=s.dist_m > self.umbral_acceso_m)
        disp = self.flota.disponibles()
        hook, self._hook_tras_calculo = self._hook_tras_calculo, None
        res = self._calcular(em, disp) if disp else {}
        self._hook_tras_calculo = hook
        filas = self._tabla(em, res)
        filas.sort(key=lambda f: (f["eta_s"] is None, f["eta_s"] or 0, f["id"]))
        return em, filas

    # ------------------------------------------------------------------ asignación
    def asignar(self, em, silencioso=False):
        """Asigna la ambulancia disponible que llegue antes a la emergencia `em`."""
        for intento in range(3):
            disp = self.flota.disponibles()
            if not disp:
                em.estado, em.nota = PENDIENTE, "Sin ambulancias disponibles: la emergencia queda en cola"
                if not silencioso:
                    self.log(f"⚠️ #{em.id}: no hay ambulancias disponibles (en cola)")
                em.candidatos = self._tabla(em, {})
                return None
            foto = {a.id: a.version for a in disp}
            res = self._calcular(em, disp)
            cambiaron = [i for i, v in foto.items()
                         if self.flota.ambulancias[i].version != v or self.flota.ambulancias[i].estado != DISPONIBLE]
            if not cambiaron:
                break
            self.log(f"🔄 #{em.id}: {', '.join(cambiaron)} cambió de ubicación/estado durante el cálculo → se recalcula")
        # solo se consideran las ambulancias cuyo estado coincide con el de la foto
        validas = {i for i in foto if self.flota.ambulancias[i].version == foto[i]
                   and self.flota.ambulancias[i].estado == DISPONIBLE}
        res = {i: r for i, r in res.items() if i in validas}
        filas = self._tabla(em, res)
        em.candidatos = filas
        posibles = [f for f in filas if f["eta_s"] is not None]
        if not posibles:
            em.estado, em.nota = PENDIENTE, "Ninguna ambulancia disponible tiene ruta posible hasta la emergencia"
            if not silencioso:
                self.log(f"⚠️ #{em.id}: ninguna ambulancia disponible tiene ruta posible")
            return None
        mejor_eta = min(f["eta_s"] for f in posibles)
        empatadas = [f for f in posibles if f["eta_s"] - mejor_eta <= self.tol_empate_s]
        empatadas.sort(key=lambda f: (f["dist_m"], f["id"]))      # desempate: ruta más corta, luego id
        elegida = empatadas[0]
        em.nota = (f"Empate entre {', '.join(f['id'] for f in empatadas)}: se elige la de ruta más corta"
                   if len(empatadas) > 1 else "")
        self._aplicar(em, self.flota.ambulancias[elegida["id"]], elegida)
        return elegida

    def _aplicar(self, em, amb, fila):
        amb.estado, amb.emergencia_id, amb.eta_s = EN_CAMINO, em.id, fila["eta_s"]
        amb.segs, amb.seg_i = fila["segs"], 0
        a0, t0, _ = amb.segs[0]
        amb.arco, amb.t = a0, t0                      # (misma posición geométrica; puede ser el sentido contrario)
        amb.version += 1
        em.estado, em.ambulancia_id, em.eta_s = ASIGNADA, amb.id, fila["eta_s"]
        em.ruta, em.dist_ruta_m = fila["ruta"], fila["dist_m"]
        self.log(f"🚑 #{em.id}: {amb.id} en camino, ETA {fila['eta_s'] / 60:.1f} min, {fila['dist_m'] / 1000:.2f} km"
                 + (f" [{em.nota}]" if em.nota else ""))

    def asignar_lote(self, emergencias):
        """Varias emergencias simultáneas: asignación voraz global (siempre el par ambulancia-emergencia más rápido)."""
        sin = list(emergencias)
        while sin:
            disp = self.flota.disponibles()
            if not disp:
                break
            mejor = None
            for em in sin:
                res = self.red.route(Pos(em.arco, em.t), [(a.id, self.flota.pos(a)) for a in disp])
                filas = [f for f in self._tabla(em, res) if f["eta_s"] is not None]
                for f in filas:
                    clave = (f["eta_s"], f["dist_m"], f["id"], em.id)
                    if mejor is None or clave < mejor[0]:
                        mejor = (clave, em, f)
            if mejor is None:
                break
            _, em, fila = mejor
            em.candidatos = [fila]
            self._aplicar(em, self.flota.ambulancias[fila["id"]], fila)
            sin.remove(em)
        for em in sin:
            self.asignar(em)                     # deja constancia (en cola / sin ruta)
        return [e for e in emergencias if e.estado == ASIGNADA]

    def asignar_pendientes(self):
        for em in self.pendientes():
            if not self.flota.disponibles():
                break
            self.asignar(em, silencioso=True)

    # ------------------------------------------------------------------ ciclo de vida
    def llegada(self, amb):
        em = self.emergencias.get(amb.emergencia_id)
        amb.estado, amb.eta_s, amb.segs, amb.seg_i = OCUPADA, None, [], 0
        amb.version += 1
        if em:
            em.estado = ATENDIENDO
            self.log(f"📍 {amb.id} llegó a la emergencia #{em.id} (en intervención)")

    def finalizar(self, em_id):
        """Finaliza la intervención: la ambulancia vuelve a estar disponible EN EL SITIO donde está."""
        em = self.emergencias[em_id]
        if em.estado == FINALIZADA:
            return
        amb = self.flota.ambulancias.get(em.ambulancia_id)
        if amb and amb.emergencia_id == em.id:
            amb.estado, amb.emergencia_id, amb.eta_s, amb.segs, amb.seg_i = DISPONIBLE, None, None, [], 0
            amb.version += 1
        em.estado = FINALIZADA
        self.log(f"✅ Emergencia #{em.id} finalizada" + (f"; {amb.id} disponible de nuevo" if amb else ""))
        self.asignar_pendientes()

    def recalcular_ruta(self, amb):
        """Recalcula la ruta de una ambulancia en camino (se movió manualmente o se cortó una vía)."""
        if amb.estado != EN_CAMINO:
            return
        em = self.emergencias[amb.emergencia_id]
        origen = Pos(amb.arco, amb.t)
        R = self.red.route(Pos(em.arco, em.t), [(amb.id, origen)])[amb.id]
        if not R.alcanzable:
            amb.estado, amb.emergencia_id, amb.eta_s, amb.segs = DISPONIBLE, None, None, []
            amb.version += 1
            em.estado, em.ambulancia_id, em.nota = PENDIENTE, None, f"{amb.id} perdió la ruta"
            self.log(f"⚠️ {amb.id} ya no tiene ruta a #{em.id}: la emergencia vuelve a la cola")
            self.asignar_pendientes()
            return
        segs, pts, largo = self.construir_ruta(origen, Pos(em.arco, em.t), R)
        extra = self._extra_acceso_s(em)
        amb.segs, amb.seg_i, amb.eta_s = segs, 0, R.eta_s + extra
        amb.arco, amb.t = segs[0][0], segs[0][1]
        em.ruta, em.dist_ruta_m, em.eta_s = pts, largo, R.eta_s + extra
        self.log(f"↻ {amb.id}: ruta recalculada hacia #{em.id}, ETA {amb.eta_s / 60:.1f} min")

    def recalcular_rutas_activas(self):
        for a in list(self.flota.ambulancias.values()):
            self.recalcular_ruta(a)
