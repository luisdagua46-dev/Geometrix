"""
partida.py — Lógica de UNA partida (un intento de un nivel).

No dibuja nada y no depende de la ventana: recibe una Entrada y avanza el
estado. Así se puede probar de forma automática (ver tests/) con un "bot".

Responsabilidades
  * Avanzar la física con delta-time y subpasos.
  * Peligros, puntos de control, fragmentos, meta, vidas.
  * Aplicar transformaciones geométricas con VALIDACIÓN: una transformación
    sólo se acepta si la geometría resultante cabe en el mundo (sin atravesar
    sólidos, con tamaño razonable). Esto evita situaciones imposibles.
  * Modo composición: cola de transformaciones M = Mn · … · M2 · M1.
"""
import math
from dataclasses import dataclass

import geometria as geo
from config import *
from nivel import Nivel
from personaje import Personaje


@dataclass
class Entrada:
    izquierda: bool = False
    derecha: bool = False
    salto_pulsado: bool = False       # flanco de subida (se acaba de pulsar)
    salto_soltado: bool = False       # flanco de bajada (se acaba de soltar)


NOMBRES = {
    "traslacion": "Traslación",
    "rotacion": "Rotación",
    "reflexion": "Reflexión",
    "escalamiento": "Escalamiento",
    "cizallamiento": "Cizallamiento",
}


class Partida:
    VIDAS = 3

    def __init__(self, definicion):
        self.defn = definicion
        self.nivel = Nivel(definicion)
        self.permitidas = set(definicion.get("permitidas", []))
        self.composicion = definicion.get("composicion", False)      # False | "libre" | "forzada"
        self.reiniciar()

    # ==================================================================
    # Estado
    # ==================================================================
    def reiniciar(self):
        self.nivel.reiniciar_dinamicos()
        self.personaje = Personaje(self.nivel.spawn)
        self.estado = "jugando"          # jugando | muriendo | victoria | derrota
        self.vidas = self.VIDAS
        self.muertes = 0
        self.tiempo = 0.0
        self.fragmentos = 0
        self.vector = list(self.defn.get("vector_inicial", (3, 0)))
        self.idx_angulo = PASOS_ANGULO.index(self.defn.get("paso_angulo", 90))
        self.objetivo_idx = 0            # 0 = personaje; i>0 = figura i-1
        self.modo_comp = self.composicion == "forzada"
        self.cola = []
        self.ultima = None               # información de la última transformación (panel)
        self.mensaje = ""
        self.tipo_mensaje = "info"
        self.t_mensaje = 0.0
        self.eventos = []
        self.t_muerte = 0.0
        self.t_fin = 0.0
        self.puntaje = 0
        self.estrellas = 0
        self.checkpoint = self._instantanea(self.nivel.spawn)

    def _instantanea(self, pos):
        return {"pos": pos, "figuras": [f.estado() for f in self.nivel.figuras]}

    def avisar(self, texto, tipo="info", duracion=2.6):
        self.mensaje, self.tipo_mensaje, self.t_mensaje = texto, tipo, duracion

    def emitir(self, *evento):
        self.eventos.append(evento)

    @property
    def total_fragmentos(self):
        return len(self.nivel.fragmentos)

    # ==================================================================
    # Bucle de actualización
    # ==================================================================
    def actualizar(self, dt, entrada):
        self.t_mensaje = max(0.0, self.t_mensaje - dt)
        if self.estado == "muriendo":
            self.t_muerte -= dt
            if self.t_muerte <= 0:
                self._reaparecer()
            return
        if self.estado in ("victoria", "derrota"):
            self.t_fin += dt
            return

        self.tiempo += dt
        p = self.personaje
        if entrada.salto_pulsado:
            p.pedir_salto()
        if entrada.salto_soltado:
            p.soltar_salto()
        eje = (1 if entrada.derecha else 0) - (1 if entrada.izquierda else 0)

        solidos = self.nivel.solidos()
        n = max(1, math.ceil(dt / PASO_FISICA))
        h = dt / n
        for _ in range(n):
            self.nivel.actualizar(h)
            if not p.paso(h, eje, solidos):
                self._morir("aplastado")
                break
            self._interacciones()
            if self.estado != "jugando":
                break
        for ev in p.eventos:
            self.eventos.append(ev)
        p.eventos = []

    # ------------------------------------------------------------------
    def _interacciones(self):
        p = self.personaje
        verts = p.vertices
        caja = geo.caja_delimitadora(verts)
        x0, y0, x1, y1 = self.nivel.limites
        if p.centro[1] < ABISMO_Y or p.centro[0] < x0 or p.centro[0] > x1:
            self._morir("vacío")
            return

        def toca(obj, forma=None):
            return geo.cajas_se_solapan(caja, obj.caja) and geo.sat_mtv(verts, forma or obj.vertices) is not None

        for o in self.nivel.obstaculos:
            if toca(o, o.hitbox):
                self._morir("espinas")
                return
        for z in self.nivel.zonas_peligro:
            if toca(z):
                self._morir("zona de peligro")
                return
        for fr in self.nivel.fragmentos:
            if not fr.recogido and toca(fr):
                fr.recogido = True
                self.fragmentos += 1
                self.emitir("fragmento", fr.centro)
        for c in self.nivel.checkpoints:
            if not c.activo and toca(c):
                for o in self.nivel.checkpoints:
                    o.activo = False
                c.activo = True
                self.checkpoint = self._instantanea((c.base[0], c.base[1] + 27.0))
                self.avisar("Punto de control guardado", "ok")
                self.emitir("checkpoint", c.base)
        if self.nivel.meta is not None and toca(self.nivel.meta):
            self._ganar()

    def _morir(self, causa):
        self.vidas -= 1
        self.muertes += 1
        self.personaje.visible = False
        self.emitir("muerte", self.personaje.centro, causa)
        if self.vidas <= 0:
            self.estado = "derrota"
            self.t_fin = 0.0
            self.emitir("derrota")
        else:
            self.estado = "muriendo"
            self.t_muerte = 0.8
            self.avisar(f"Has caído ({causa}). Vidas: {self.vidas}", "error")

    def _reaparecer(self):
        p = self.personaje
        p.reiniciar(self.checkpoint["pos"])
        p.visible = True
        for f, e in zip(self.nivel.figuras, self.checkpoint["figuras"]):
            f.poner_estado(e)
            f.historial = []
        self.cola = []
        self.objetivo_idx = 0
        self.estado = "jugando"

    def _ganar(self):
        self.estado = "victoria"
        self.t_fin = 0.0
        bono_tiempo = max(0, int(200 - self.tiempo))
        self.puntaje = self.fragmentos * 100 + bono_tiempo + self.vidas * 150
        todos = self.fragmentos == self.total_fragmentos
        self.estrellas = 1 + (1 if todos else 0) + (1 if self.muertes == 0 else 0)
        self.emitir("victoria")

    # ==================================================================
    # Objetivo, parámetros de transformación
    # ==================================================================
    @property
    def objetivo(self):
        if self.objetivo_idx == 0:
            return self.personaje
        return self.nivel.figuras[self.objetivo_idx - 1]

    @property
    def nombre_objetivo(self):
        return "Personaje" if self.objetivo_idx == 0 else self.objetivo.nombre

    def ciclar_objetivo(self):
        total = 1 + len(self.nivel.figuras)
        if total == 1:
            self.avisar("Este nivel no tiene figuras manipulables", "info")
            return
        self.objetivo_idx = (self.objetivo_idx + 1) % total
        self.emitir("menu")
        self.avisar(f"Objetivo: {self.nombre_objetivo}", "info", 1.6)

    def ajustar_vector(self, dx, dy):
        self.vector[0] = max(-VECTOR_MAX, min(VECTOR_MAX, self.vector[0] + dx))
        self.vector[1] = max(-VECTOR_MAX, min(VECTOR_MAX, self.vector[1] + dy))
        self.emitir("menu")

    def poner_vector(self, a, b):
        self.vector = [max(-VECTOR_MAX, min(VECTOR_MAX, a)), max(-VECTOR_MAX, min(VECTOR_MAX, b))]

    @property
    def paso_angulo(self):
        return PASOS_ANGULO[self.idx_angulo]

    def ciclar_paso_angulo(self):
        self.idx_angulo = (self.idx_angulo + 1) % len(PASOS_ANGULO)
        self.emitir("menu")

    def poner_paso_angulo(self, grados):
        self.idx_angulo = PASOS_ANGULO.index(grados)

    # ==================================================================
    # Construcción de matrices
    # ==================================================================
    def _pivote(self, obj):
        """En modo composición el pivote es FIJO (el punto O del nivel); si no, el centro del objeto."""
        if self.modo_comp:
            return self.nivel.pivote or (0.0, 0.0)
        return obj.centro

    def _construir(self, nombre, obj, kw):
        piv = self._pivote(obj)
        if nombre == "traslacion":
            a, b = self.vector
            return (geo.matriz_traslacion(a * TILE, b * TILE), f"T({a:g},{b:g})", f"vector v = ({a:g}, {b:g})")
        if nombre == "rotacion":
            grados = kw["signo"] * self.paso_angulo
            M = geo.rotacion_alrededor(grados, piv)
            return (M, f"R({grados:+g}°)", f"θ = {grados:g}° alrededor de {geo.formatear_punto(geo.pixeles_a_unidades(piv, TILE))}")
        if nombre == "reflexion":
            eje, propio = kw["eje"], kw.get("propio", False)
            base = piv
            usa_nivel = (not self.modo_comp) and obj is self.personaje and not propio
            if eje == "y":              # eje vertical: (x, y) -> (-x, y)
                x0 = base[0]
                if usa_nivel and self.nivel.eje_vertical is not None:
                    x0 = self.nivel.eje_vertical
                return (geo.reflexion_vertical_en(x0), "Fy", f"reflexión respecto a la recta x = {x0 / TILE:g}")
            y0 = base[1]
            if usa_nivel and self.nivel.eje_horizontal is not None:
                y0 = self.nivel.eje_horizontal
            return (geo.reflexion_horizontal_en(y0), "Fx", f"reflexión respecto a la recta y = {y0 / TILE:g}")
        if nombre == "escalamiento":
            sx, sy = kw["sx"], kw["sy"]
            return (geo.escalamiento_alrededor(sx, sy, piv), f"S({sx:g},{sy:g})", f"factores sx = {sx:g}, sy = {sy:g}")
        if nombre == "cizallamiento":
            kx, ky = kw["kx"], kw["ky"]
            return (geo.cizallamiento_alrededor(kx, ky, piv), f"H({kx:g},{ky:g})", f"kx = {kx:g}, ky = {ky:g}")
        raise ValueError(nombre)

    # ==================================================================
    # Validación de un estado transformado
    # ==================================================================
    def probar_estado(self, obj, estado):
        """¿Puede 'obj' adoptar este estado (centro, forma)? -> (ok, estado_final, motivo)."""
        centro, forma = estado
        verts = obj.vertices_hipoteticos(centro, forma)
        w, h = obj.dimensiones(verts)
        det = abs(geo.determinante_lineal(forma))
        es_pj = obj is self.personaje
        if es_pj and (min(w, h) < DIM_MIN_PERSONAJE or max(w, h) > DIM_MAX_PERSONAJE):
            return False, None, "Tamaño fuera de los límites permitidos"
        if not es_pj and (max(w, h) > DIM_MAX_FIGURA or min(w, h) < 6):
            return False, None, "La figura quedaría demasiado grande o pequeña"
        if det < 0.08 or det > 12:
            return False, None, "Deformación excesiva"
        x0, y0, x1, y1 = self.nivel.limites
        if not (x0 <= centro[0] <= x1 and y0 <= centro[1] <= y1):
            return False, None, "El destino queda fuera del mundo"
        if es_pj:
            previo = obj.estado()
            obj.poner_estado(estado)
            ok = obj.desenterrar(self.nivel.solidos())
            final = obj.estado()
            obj.poner_estado(previo)
            if not ok:
                return False, None, "No hay espacio suficiente para esa transformación"
            return True, final, ""
        caja = geo.caja_delimitadora(verts)
        for s in self.nivel.solidos(excluir=obj) + [self.personaje]:
            if geo.cajas_se_solapan(caja, s.caja) and geo.sat_mtv(verts, s.vertices) is not None:
                return False, None, "La figura chocaría con otro objeto"
        return True, estado, ""

    def _aplicar(self, obj, M, nombre, etiqueta, detalle, pasos=None):
        nuevo = obj.estado_tras(M)
        ok, final, motivo = self.probar_estado(obj, nuevo)
        if not ok:
            self.avisar(motivo, "error")
            self.emitir("bloqueado")
            return False
        antes = obj.centro
        obj.historial.append(obj.estado())
        if len(obj.historial) > 60:
            obj.historial.pop(0)
        obj.poner_estado(final)
        if obj is self.personaje and nombre in ("Traslación", "Reflexión", "Composición"):
            self.personaje.vel[1] = 0.0
        self.ultima = {
            "nombre": nombre, "etiqueta": etiqueta, "detalle": detalle, "matriz": M,
            "antes": geo.pixeles_a_unidades(antes, TILE),
            "despues": geo.pixeles_a_unidades(obj.centro, TILE),
            "objetivo": self.nombre_objetivo, "pasos": pasos,
        }
        self.avisar(f"{nombre} aplicada a {self.nombre_objetivo}", "ok", 1.8)
        self.emitir("transformacion", obj.centro)
        return True

    # ==================================================================
    # API de transformaciones (la usan el teclado y el bot de pruebas)
    # ==================================================================
    def transformar(self, nombre, **kw):
        if self.estado != "jugando":
            return False
        if nombre not in self.permitidas:
            self.avisar("Esa transformación no está disponible en este nivel", "error")
            self.emitir("bloqueado")
            return False
        obj = self.objetivo
        M, etiqueta, detalle = self._construir(nombre, obj, kw)
        if self.modo_comp:
            if len(self.cola) >= COLA_MAX:
                self.avisar(f"La cola admite como máximo {COLA_MAX} pasos", "error")
                return False
            self.cola.append({"matriz": M, "etiqueta": etiqueta, "detalle": detalle})
            self.emitir("menu")
            return True
        return self._aplicar(obj, M, NOMBRES[nombre], etiqueta, detalle)

    def trasladar(self):
        return self.transformar("traslacion")

    def rotar(self, signo):
        return self.transformar("rotacion", signo=signo)

    def reflejar(self, eje, propio=False):
        return self.transformar("reflexion", eje=eje, propio=propio)

    def escalar(self, sx, sy=None):
        return self.transformar("escalamiento", sx=sx, sy=sx if sy is None else sy)

    def cizallar(self, kx, ky):
        return self.transformar("cizallamiento", kx=kx, ky=ky)

    # ---- deshacer ----------------------------------------------------
    def deshacer(self):
        if self.estado != "jugando":
            return False
        obj = self.objetivo
        if not obj.historial:
            self.avisar("No hay transformaciones que deshacer", "info")
            return False
        previo = obj.historial[-1]
        ok, final, motivo = self.probar_estado(obj, previo)
        if not ok:
            self.avisar("No se puede deshacer aquí: " + motivo.lower(), "error")
            self.emitir("bloqueado")
            return False
        obj.historial.pop()
        obj.poner_estado(final)
        self.avisar("Transformación deshecha (matriz inversa)", "info", 1.5)
        self.emitir("transformacion", obj.centro)
        return True

    # ---- composición -------------------------------------------------
    def alternar_composicion(self):
        if self.composicion != "libre":
            if self.composicion == "forzada":
                self.avisar("En este nivel siempre se trabaja en modo composición", "info")
            else:
                self.avisar("Este nivel no usa el modo composición", "info")
            return False
        self.modo_comp = not self.modo_comp
        self.cola = []
        self.avisar("Modo composición: " + ("ACTIVADO (pivote fijo O)" if self.modo_comp else "desactivado"), "info")
        self.emitir("menu")
        return True

    def matriz_cola(self, invertida=False):
        """M = Mn · … · M2 · M1 (M1 se aplica primero). invertida=True aplica el orden contrario."""
        mats = [c["matriz"] for c in self.cola]
        if not invertida:
            mats = list(reversed(mats))       # componer(Mn, ..., M1)
        return geo.componer(*mats) if mats else geo.identidad()

    def borrar_ultimo_paso(self):
        if self.cola:
            self.cola.pop()
            self.emitir("menu")

    def ejecutar_cola(self):
        if self.estado != "jugando" or not self.modo_comp:
            return False
        if not self.cola:
            self.avisar("La cola está vacía: añade transformaciones primero", "info")
            return False
        M = self.matriz_cola()
        etiquetas = " → ".join(c["etiqueta"] for c in self.cola)
        ok = self._aplicar(self.objetivo, M, "Composición", etiquetas, f"M = {' · '.join(reversed([c['etiqueta'] for c in self.cola]))}",
                           pasos=[c["etiqueta"] for c in self.cola])
        if ok:
            self.cola = []
        return ok

    def info_cola(self):
        """Datos para mostrar en el panel: resultado en el orden elegido y en el orden contrario."""
        if not self.cola:
            return None
        obj = self.objetivo
        c1 = geo.aplicar_matriz(self.matriz_cola(), obj.centro)
        c2 = geo.aplicar_matriz(self.matriz_cola(True), obj.centro)
        return {
            "pasos": [c["etiqueta"] for c in self.cola],
            "M": self.matriz_cola(),
            "destino": geo.pixeles_a_unidades(c1, TILE),
            "destino_invertido": geo.pixeles_a_unidades(c2, TILE),
            "difieren": geo.distancia(c1, c2) > 1.0,
        }

    # ---- vista previa ------------------------------------------------
    def vista_previa(self):
        """Fantasma del resultado de la próxima acción (traslación o cola). None si no aplica."""
        if self.estado != "jugando":
            return None
        obj = self.objetivo
        if self.cola:
            M = self.matriz_cola()
        elif not self.modo_comp and "traslacion" in self.permitidas:
            M = geo.matriz_traslacion(self.vector[0] * TILE, self.vector[1] * TILE)
        else:
            return None
        nuevo = obj.estado_tras(M)
        ok, final, _ = self.probar_estado(obj, nuevo)
        est = final if ok else nuevo
        return {
            "vertices": obj.vertices_hipoteticos(*est),
            "valido": ok,
            "origen": obj.centro,
            "destino": est[0],
        }
