# GEOMETRIX

**Videojuego de plataformas 2D educativo en Python + Pygame** donde las transformaciones geométricas
(traslación, rotación, reflexión, escalamiento, cizallamiento y su composición) son las *herramientas*
para resolver los niveles. Proyecto de la asignatura **Geometría Vectorial y Analítica** — Universidad Nacional de Colombia.

---

## 1. Descripción

El jugador controla un personaje poligonal que debe llegar al portal META de cada nivel. Los obstáculos
(abismos, muros, túneles bajos, rendijas, canales diagonales, losas elevadas) **no se pueden superar sólo
saltando**: exigen aplicar la matriz de transformación adecuada al personaje o a "figuras" manipulables del escenario.
Cada transformación modifica de verdad las coordenadas de los vértices y, por tanto, la colisión.

## 2. Objetivos

* Aplicar vectores, matrices y coordenadas homogéneas en una aplicación computacional real.
* Visualizar cómo cada matriz transforma una figura y comprobar que **A·B ≠ B·A** en general.
* Mantener coherencia entre lo que se ve y lo que colisiona (la geometría es el motor, no un adorno).

## 3. Características

* 8 niveles progresivos, cada uno con nombre, objetivo, instrucciones, condición de victoria y explicación matemática.
* Física con *delta time* y subpasos (independiente de los FPS), salto variable, *coyote time* y *jump buffer*.
* Plataformas estáticas y móviles, espinas, zonas de peligro, puntos de control, fragmentos, vidas, estrellas y puntaje.
* Cinco transformaciones + **modo composición** (cola de pasos con vista previa y comparación de órdenes).
* Colisiones con polígonos reales transformados (SAT) y validación que impide situaciones imposibles.
* **Modo demostración** independiente (laboratorio con el triángulo A(1,1) B(3,1) C(2,3) y comparación T·R vs R·T).
* Interfaz moderna: fondo animado con paralaje, transiciones, partículas, panel de matrices en vivo, ayuda por nivel.
* Sonidos sintetizados por código (no hay archivos de audio; si no hay dispositivo de sonido el juego sigue funcionando).
* Progreso guardado (`progreso.json`). 101 pruebas automatizadas, incluidas soluciones automáticas de los 8 niveles.

## 4. Requisitos

* Python 3.9 o superior · Pygame 2.5 o superior (`requirements.txt`).

## 5. Instalación

```bash
cd geometrix
python -m venv .venv                # opcional
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 6. Ejecución

```bash
python main.py                      # jugar
python -m unittest discover -s tests -t .   # ejecutar las pruebas (≈ 20 s)
python tests/bot.py                 # resolver automáticamente los 8 niveles y mostrar el resultado
```

En la pantalla de selección de niveles, la tecla **U** desbloquea todos los niveles (útil para presentarlo).
**F11** (o **Alt+Enter**) alterna pantalla completa. La ventana es redimensionable: el juego se escala conservando la proporción 16:9 (con barras negras si hace falta) y el ratón sigue funcionando correctamente.

## 7. Controles

| Acción | Tecla |
|---|---|
| Mover | `A` `D` o `←` `→` |
| Saltar (mantener = más alto) | `ESPACIO` `W` `↑` |
| Traslación (aplicar el vector) | `T` |
| Editar el vector de traslación | `J` `L` (x) · `K` `I` (y) |
| Rotación −θ / +θ | `Q` / `E` |
| Cambiar el paso del ángulo (15°, 30°, 45°, 90°) | `Z` |
| Reflexión respecto al eje Y / eje X | `F` / `G` (con `SHIFT`: ejes propios del objeto) |
| Escalamiento uniforme ×1,25 / ÷1,25 | `+` / `−` |
| Escalamiento no uniforme (sx− sx+ sy− sy+) | `1` `2` `3` `4` |
| Cizallamiento horizontal / vertical (`SHIFT` invierte) | `H` / `V` |
| Deshacer (aplica la matriz inversa) | `U` |
| Cambiar objetivo: personaje ↔ figuras | `TAB` |
| Modo composición (niveles 7 y 8) | `C` · ejecutar `ENTER` · borrar paso `RETROCESO` |
| Reiniciar nivel · ayuda del nivel · pausa | `R` · `F1` · `ESC` / `P` |
| Pantalla completa / ventana | `F11` o `Alt+Enter` |

El panel derecho muestra, en tiempo real, el objetivo, el vector, el ángulo, la matriz de la última transformación,
las coordenadas inicial y final, la matriz de forma acumulada y (en composición) la cola con el resultado de ambos órdenes.

## 8. Estructura de archivos

```
geometrix/
├── main.py             Punto de entrada.
├── config.py           Constantes: ventana, física, colores, controles.
├── geometria.py        Núcleo matemático puro (sin Pygame): vectores, matrices, transformaciones, SAT.
├── transformable.py    ObjetoTransformable: vértices = T(centro) · FORMA · base.
├── personaje.py        Física y colisiones del personaje; dibujo.
├── nivel.py            Mapa ASCII → sólidos, peligros, figuras, plataformas móviles; dibujo.
├── niveles.py          Definición de los 8 niveles (+ solución para las pruebas).
├── partida.py          Lógica de una partida: transformaciones validadas, composición, vidas, checkpoints.
├── camara.py           Cámara y conversión mundo → pantalla.
├── particulas.py       Partículas.
├── audio.py            Efectos sintetizados, tolerante a fallos.
├── utilidades.py       Fuentes, texto, primitivas de dibujo, progreso.
├── interfaz.py         Menús, HUD, panel de transformaciones, pantallas.
├── demostracion.py     Modo educativo.
├── motor_juego.py      Bucle principal y máquina de estados.
├── tests/              test_geometria.py · test_partida.py · test_modulos.py · bot.py
├── requirements.txt
└── README.md
```

Dependencias en un solo sentido: `geometria` ← `transformable` ← `personaje`/`nivel` ← `partida` ← `motor_juego`;
`interfaz` y `demostracion` no importan al motor (reciben la aplicación como parámetro).

## 9. Explicación matemática

### 9.1 Convenciones
* **Coordenadas del mundo cartesianas** (X → derecha, **Y → arriba**); 1 unidad = 40 px. Pygame dibuja con Y hacia abajo,
  así que la conversión sólo se hace al dibujar: `geometria.cartesiano_a_pantalla(p, origen, escala) = (ox + x·e, oy − y·e)`
  (equivale a la matriz `T(ox,oy)·S(e,−e)`). La gravedad es negativa y el salto positivo, como en un plano cartesiano.
* **Vectores columna** y coordenadas homogéneas: el punto (x, y) es (x, y, 1)ᵀ y la transformación se aplica `p' = M·p`.
* En `M = Mₙ·…·M₂·M₁` la **primera** operación aplicada es la de la **derecha** (`componer(Mₙ, …, M₁)`).
* Ángulos positivos: antihorarios.

### 9.2 Matrices (implementadas en `geometria.py`)

| Transformación | Matriz |
|---|---|
| Traslación T(a,b) | `[[1,0,a],[0,1,b],[0,0,1]]` |
| Rotación R(θ) | `[[cosθ,−sinθ,0],[sinθ,cosθ,0],[0,0,1]]` |
| Escalamiento S(sx,sy) | `[[sx,0,0],[0,sy,0],[0,0,1]]` |
| Reflexión eje X (Fx) | `[[1,0,0],[0,−1,0],[0,0,1]]` |
| Reflexión eje Y (Fy) | `[[−1,0,0],[0,1,0],[0,0,1]]` |
| Cizallamiento H(kx,ky) | `[[1,kx,0],[ky,1,0],[0,0,1]]` |

* **Alrededor de un punto C:** `M_C = T(C)·M·T(−C)` (`alrededor_de`). Reflexión respecto a la recta `x = k`: `T(k,0)·Fy·T(−k,0)`, es decir `x' = 2k − x`.
* **Propiedades usadas en los niveles:** R y T conservan distancias (isometrías); `det R = 1`; `det F = −1` (invierte la orientación);
  `det S = sx·sy` (factor de área); `det H = 1 − kx·ky` (con un solo parámetro conserva el área); `F·F = I`; `M·M⁻¹ = I` (tecla U).
* **Coordenadas homogéneas:** con w = 1 un punto se traslada; con w = 0 un vector libre no (probado en `test_geometria.py`).

### 9.3 Composición y no conmutatividad
Con P = (1, 0), R(90°) y T(2,0):

```
T(2,0)·R(90°)·P = (2, 1)      (rotar y después trasladar)
R(90°)·T(2,0)·P = (0, 3)      (trasladar y después rotar)
```
La rotación es respecto a un punto **fijo** (el origen en la demostración; el pivote O en los niveles 7 y 8): si primero se traslada,
el punto queda más lejos del centro de giro y describe un círculo mayor. El modo demostración y el nivel 7 muestran ambos resultados,
calculados con las funciones reales de `geometria.py` (no hay valores escritos a mano).

### 9.4 Cómo se integra la geometría en la mecánica
Todo objeto transformable guarda: polígono base (coordenadas locales), un **centro** y una **matriz de forma** acumulada.
Los vértices del mundo salen siempre de `T(centro)·FORMA·base`. Una transformación mundial `M` se aplica así:
`centro' = M·centro` y `FORMA' = lineal(M)·FORMA` (equivale a multiplicar todos los vértices por `M`).
Como apariencia, vértices y colisión provienen de la misma matriz, **no pueden desincronizarse**. El personaje tiene una esquina recortada
(polígono asimétrico) para que reflejarlo o girarlo cambie realmente su forma.

### 9.5 Colisiones
* **SAT (Teorema del Eje Separador)** entre polígonos convexos: se proyectan ambos polígonos sobre las normales de sus aristas; si algún eje los
  separa no hay colisión; si no, el eje de menor solape da el **vector mínimo de traslación (MTV)** con el que se empuja al personaje fuera.
* La física avanza en subpasos de ≤ 1/120 s: mover en X y resolver, mover en Y y resolver. El suelo se detecta cuando la normal del MTV apunta hacia arriba (`n_y > 0,6`),
  lo que funciona también en rampas y con el personaje rotado o cizallado. Los bloques contiguos se fusionan en rectángulos para evitar colisiones "fantasma".
* **Validación de transformaciones** (`Partida.probar_estado`): se calcula el estado resultante y se acepta sólo si (1) el tamaño está dentro de límites,
  (2) |det| es razonable, (3) queda dentro del mundo y (4) no se solapa con sólidos; para el personaje se permite un pequeño empuje (≤ 30 px) que lo "desentierra"
  (p. ej. al crecer apoyado en el suelo). Si no es posible la acción se rechaza con un mensaje. Una figura no puede transformarse si chocaría con el personaje.
* Peligros: hitboxes algo menores que el dibujo (justas para el jugador); aplastamiento = muerte.

## 10. Descripción de los niveles

| # | Nombre | Mecánica y reto |
|---|---|---|
| 1 | Movimiento y vectores | Posición P y velocidad v (visibles en el HUD), saltos, escalones, espinas, plataforma móvil, checkpoint. |
| 2 | Traslación | Vector T(a,b) editable con fantasma de destino: abismo de 7 u, muro de 7 u y meseta a 6 u de altura. |
| 3 | Rotación | R(θ) con paso configurable: túnel de 40 px (girar 90° baja la altura de 52 a 36 px) y tablón vertical que gira 90° y se vuelve puente. |
| 4 | Reflexión | Ejes de simetría del escenario (`x = 17,5`, `y = 5,65`): cruzar un muro, reflejar una rampa (figura) y subir a una losa. |
| 5 | Escalamiento | Rendija de 30 px (`sy = 0,8³`) y portal flotante que sólo se alcanza creciendo (`s = 1,25⁴`). Escalamiento uniforme y no uniforme. |
| 6 | Cizallamiento | Tablón → rampa con `ky = 0,5`; canal diagonal a 45° que sólo admite al personaje cizallado con `kx = 1`. |
| 7 | Composición | Cola de pasos respecto al pivote O: «girar 90° y trasladar (4,0)» sube a la losa; el orden inverso cae en espinas. |
| 8 | Desafío geométrico | Cinco pruebas seguidas (rotar, trasladar, reflejar, escalar y componer) con todas las herramientas. |

## Pruebas y verificación

* `tests/test_geometria.py` (44): vectores, matrices, homogéneas, composición, alrededor de un punto, inversa, SAT, conversión de coordenadas,
  triángulo de ejemplo, valores `(2,1)` y `(0,3)`, con tolerancias numéricas.
* `tests/test_partida.py` (39): caída, movimiento, salto, salto variable, independencia de FPS (30/60/144), paredes, techos, plataformas móviles, peligros,
  checkpoints, transformaciones (vértices = matriz modelo, reflexión cambia el signo, escalamiento cambia dimensiones, deshacer), rechazos, composición,
  **los 8 niveles se completan con un bot** y **sin las transformaciones no se completan** los niveles 2 a 8.
* `tests/test_modulos.py` (18): importación de todos los módulos, `geometria.py` sin dependencia de Pygame, navegación por todas las pantallas,
  pausa/reinicio, teclas de transformación, progreso guardado, derrota, modo demostración, ayudas de los 8 niveles, funcionamiento sin audio.

Limitación conocida: las pruebas se ejecutan sin pantalla (driver `dummy` de SDL); la *sensación* de los controles y la fluidez visual
deben comprobarse jugando en un equipo con ventana.
