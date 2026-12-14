"""
bot.py — Jugador automático para las pruebas. Ejecuta la "solucion" de cada nivel
(lista de pasos definida en niveles.py) sobre una Partida real, cuadro a cuadro
a 60 FPS, sin ventana. Si un paso de transformación es rechazado, lanza error.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import TILE, VEL_MAX
from partida import Partida, Entrada

DT = 1.0 / 60.0


class Fallo(Exception):
    pass


class Bot:
    def __init__(self, partida):
        self.p = partida
        self.frames = 0
        self.log = []

    # ---- primitivas --------------------------------------------------
    def frame(self, izq=False, der=False, pulsar=False, soltar=False):
        self.p.actualizar(DT, Entrada(izquierda=izq, derecha=der, salto_pulsado=pulsar, salto_soltado=soltar))
        self.frames += 1
        if self.p.estado == "derrota":
            raise Fallo(f"derrota en paso {self.log[-1] if self.log else '?'} pos={self.pos()}")
        if self.frames > 60 * 400:
            raise Fallo("tiempo excedido")

    def pos(self):
        c = self.p.personaje.centro
        return (round(c[0] / TILE, 2), round(c[1] / TILE, 2))

    def x(self):
        return self.p.personaje.centro[0] / TILE

    def esperar_vivo(self):
        while self.p.estado == "muriendo":
            self.frame()

    def caminar(self, x, max_s=25):
        for _ in range(int(max_s * 60)):
            self.esperar_vivo()
            if self.p.estado == "victoria":
                return
            resto = x - self.x()
            vx = self.p.personaje.vel[0] / TILE
            freno = vx * vx / (2 * 3400 / TILE) if abs(vx) > 0 else 0
            if abs(resto) <= 0.04 or (resto * vx > 0 and abs(resto) <= freno + 0.02):
                break
            self.frame(izq=resto < 0, der=resto > 0)
        for _ in range(40):
            if abs(self.p.personaje.vel[0]) < 3:
                break
            self.frame()

    def caer(self):
        for _ in range(240):
            if self.p.personaje.en_suelo:
                return
            self.frame()

    def saltar(self, x, mantener=False):
        d = 1 if x > self.x() else -1
        self.frame(izq=d < 0, der=d > 0, pulsar=True)
        for i in range(240):
            if self.p.estado == "victoria":
                return
            pj = self.p.personaje
            llego = d * (x - self.x()) <= 0.03
            if (not mantener) and llego:
                break
            if i > 6 and pj.en_suelo:
                break
            self.frame(izq=d < 0, der=d > 0)
        self.caer()
        for _ in range(40):
            if abs(self.p.personaje.vel[0]) < 3:
                break
            self.frame()

    def saltar_arriba(self):
        self.frame(pulsar=True)
        for _ in range(60):
            self.frame()

    def esperar(self, s):
        for _ in range(int(s * 60)):
            self.frame()

    def esperar_movil(self, i, x, tol):
        m = self.p.nivel.moviles[i]
        for _ in range(60 * 30):
            if abs(m.pos[0] / TILE - x) <= tol:
                return
            self.frame()
        raise Fallo("la plataforma móvil no llegó")

    def exigir(self, ok, nombre):
        if not ok:
            raise Fallo(f"transformación rechazada: {nombre} ({self.p.mensaje}) pos={self.pos()}")

    # ---- ejecutar un paso -------------------------------------------
    def paso(self, s):
        self.log.append(s)
        n = s[0]
        p = self.p
        if n == "caminar": self.caminar(s[1])
        elif n == "saltar": self.saltar(s[1], s[2] if len(s) > 2 else False)
        elif n == "saltar_arriba": self.saltar_arriba()
        elif n == "caer": self.caer()
        elif n == "esperar": self.esperar(s[1])
        elif n == "esperar_movil": self.esperar_movil(s[1], s[2], s[3])
        elif n == "vector": p.poner_vector(s[1], s[2])
        elif n == "angulo": p.poner_paso_angulo(s[1])
        elif n == "rotar": self.exigir(p.rotar(s[1]), "rotar")
        elif n == "trasladar": self.exigir(p.trasladar(), "trasladar")
        elif n == "reflejar": self.exigir(p.reflejar(s[1], s[2]), "reflejar")
        elif n == "escalar": self.exigir(p.escalar(s[1], s[2]), "escalar")
        elif n == "cizallar": self.exigir(p.cizallar(s[1], s[2]), "cizallar")
        elif n == "deshacer": self.exigir(p.deshacer(), "deshacer")
        elif n == "objetivo":
            p.objetivo_idx = s[1]
        elif n == "comp":
            if p.modo_comp != s[1]:
                self.exigir(p.alternar_composicion(), "comp")
        elif n == "ejecutar": self.exigir(p.ejecutar_cola(), "ejecutar")
        else:
            raise Fallo("paso desconocido " + str(s))
        # estabilizar un instante tras cada acción
        if n in ("rotar", "trasladar", "reflejar", "escalar", "cizallar", "ejecutar", "deshacer"):
            for _ in range(20):
                self.frame()


def resolver(definicion):
    """Ejecuta la solución. Devuelve la Partida (comprobar .estado == 'victoria')."""
    p = Partida(definicion)
    b = Bot(p)
    for s in definicion["solucion"]:
        b.paso(s)
        if p.estado == "victoria":
            break
    for _ in range(180):
        if p.estado == "victoria":
            break
        b.frame()
    return p, b


if __name__ == "__main__":
    import niveles
    for i in range(1, niveles.NUM_NIVELES + 1):
        d = niveles.obtener_nivel(i)
        try:
            p, b = resolver(d)
            print(f"Nivel {i}: {p.estado:9s} t={p.tiempo:5.1f}s fragmentos={p.fragmentos}/{p.total_fragmentos} muertes={p.muertes}")
        except Fallo as e:
            print(f"Nivel {i}: FALLO -> {e}")
