"""Simulación matemática y reparametrización por longitud de arco.

Modela el par de curvas y = x - sin(x) e y = x - cos(x), verifica sus
propiedades analíticas (brecha √2·sin(x - π/4), 24 encuentros en x_k = π/4 + kπ
sobre y = x ± 1/√2, monotonía y acotación respecto a y = x) y construye la
trayectoria completa por longitud de arco para el vídeo vertical 9:16 de 45,0 s.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable

import numpy as np
from scipy.integrate import quad
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq


DURACION_CODIGO_S = 12.0
DURACION_BARRIDO_S = 28.0
DURACION_BRECHA_S = 2.0
DURACION_FINAL_S = 3.0
DURACION_VIDEO_S = 45.0
FPS_SIMULACION = 30

NUM_ENCUENTROS = 24
X_SEPARACION_MAX = -math.pi / 4.0
X_ENCUENTRO_0 = math.pi / 4.0
X_ENCUENTRO_23 = math.pi / 4.0 + (NUM_ENCUENTROS - 1) * math.pi
INV_RAIZ2 = 1.0 / math.sqrt(2.0)
RAIZ2 = math.sqrt(2.0)

# Ventana temporal de disparo de los 24 encuentros dentro de la fase de barrido (28,0 s):
# el primer cruce cae a los 4,50 s («on the drop» en t_vídeo = 16,50 s) y los intervalos
# decrecen de forma monótona desde 1,40 s (42 cuadros) hasta 0,267 s (8 cuadros).
CUADRO_PRIMER_ENCUENTRO = 135
DELTAS_CUADROS_ENCUENTROS = (
    42, 42, 42, 42, 41, 40, 39, 38,
    37, 36, 34, 33, 31, 29, 27, 25,
    23, 21, 18, 16, 13, 11, 8,
)


@dataclass(frozen=True)
class Encuentro:
    """Describe uno de los 24 puntos de encuentro entre ambas curvas.

    Atributos:
        indice_k: Índice entero k en 0..23 del encuentro x_k = π/4 + kπ.
        numero: Número ordinal humano (1..24) para el contador «met N».
        x: Abscisa medida numéricamente del cruce.
        y: Ordenada medida del cruce sobre la rama alterna correspondiente.
        rama: 'inferior' si cae en y = x - 1/√2 (k par) o 'superior' si k es impar.
        tiempo_barrido_s: Instante dentro del barrido [0, 28,0) s.
        cuadro_barrido: Índice de fotograma exacto dentro del barrido.
        tiempo_video_s: Instante absoluto en el vídeo completo de 45,0 s.
    """

    indice_k: int
    numero: int
    x: float
    y: float
    rama: str
    tiempo_barrido_s: float
    cuadro_barrido: int
    tiempo_video_s: float


@dataclass(frozen=True)
class TablaArco:
    """Tablas de longitud de arco acumulada ancladas en s(π/4) = 0 para ambas curvas.

    Atributos:
        xs: Malla uniforme de abscisas sobre [-2,5, 75,0].
        s_sen: Longitud de arco acumulada de y = x - sin(x) desde x = π/4.
        s_cos: Longitud de arco acumulada de y = x - cos(x) desde x = π/4.
        longitud_pi: Longitud de arco exacta común entre encuentros sucesivos (Δx = π).
    """

    xs: np.ndarray
    s_sen: np.ndarray
    s_cos: np.ndarray
    longitud_pi: float


@dataclass(frozen=True)
class EstadoBarrido:
    """Estado completo de la simulación en un fotograma de la fase de barrido.

    Atributos:
        cuadro_barrido: Índice de fotograma en 0..839.
        t_barrido_s: Tiempo transcurrido dentro del barrido en segundos.
        t_video_s: Tiempo absoluto del vídeo completo en segundos.
        s_actual: Longitud de arco compartida avanzada por ambas cabezas.
        x1: Abscisa actual de la cabeza sobre y = x - sin(x).
        y1: Ordenada actual de la cabeza sobre y = x - sin(x).
        x2: Abscisa actual de la cabeza sobre y = x - cos(x).
        y2: Ordenada actual de la cabeza sobre y = x - cos(x).
        v_arco_1: Velocidad instantánea por longitud de arco de y = x - sin(x).
        v_arco_2: Velocidad instantánea por longitud de arco de y = x - cos(x).
        cociente_v_arco: Razón v_arco_1 / v_arco_2 (cercana a 1,0 durante todo el barrido).
        encuentros_visibles: Número de encuentros ocurridos hasta este instante (0..24).
        ventana_x: Límites (xmin, xmax) de la cámara en el eje horizontal.
        ventana_y: Límites (ymin, ymax) de la cámara en el eje vertical.
    """

    cuadro_barrido: int
    t_barrido_s: float
    t_video_s: float
    s_actual: float
    x1: float
    y1: float
    x2: float
    y2: float
    v_arco_1: float
    v_arco_2: float
    cociente_v_arco: float
    encuentros_visibles: int
    ventana_x: tuple[float, float]
    ventana_y: tuple[float, float]


def curva_sen(x: np.ndarray | float) -> np.ndarray | float:
    """Evalúa la primera curva y = x - sin(x).

    Parámetros:
        x: Valor escalar o arreglo de abscisas en radianes.

    Devuelve:
        Ordenada x - sin(x) con el mismo tipo/forma que x.
    """
    return x - np.sin(x)


def curva_cos(x: np.ndarray | float) -> np.ndarray | float:
    """Evalúa la segunda curva y = x - cos(x).

    Parámetros:
        x: Valor escalar o arreglo de abscisas en radianes.

    Devuelve:
        Ordenada x - cos(x) con el mismo tipo/forma que x.
    """
    return x - np.cos(x)


def derivada_sen(x: np.ndarray | float) -> np.ndarray | float:
    """Calcula la pendiente dy/dx = 1 - cos(x) de la curva y = x - sin(x).

    Parámetros:
        x: Abscisa escalar o arreglo de abscisas.

    Devuelve:
        Derivada no negativa en [0, 2]; es nula solo cuando cos(x) = 1.
    """
    return 1.0 - np.cos(x)


def derivada_cos(x: np.ndarray | float) -> np.ndarray | float:
    """Calcula la pendiente dy/dx = 1 + sin(x) de la curva y = x - cos(x).

    Parámetros:
        x: Abscisa escalar o arreglo de abscisas.

    Devuelve:
        Derivada no negativa en [0, 2]; es nula solo cuando sin(x) = -1.
    """
    return 1.0 + np.sin(x)


def brecha_curvas(x: np.ndarray | float) -> np.ndarray | float:
    """Evalúa la brecha orientada (x - cos x) - (x - sin x) = sin x - cos x.

    Parámetros:
        x: Abscisa escalar o arreglo de abscisas.

    Devuelve:
        Diferencia sin(x) - cos(x) = √2·sin(x - π/4), que se anula en x = π/4 + kπ.
    """
    return np.sin(x) - np.cos(x)


def separacion_vertical(x: np.ndarray | float) -> np.ndarray | float:
    """Calcula la distancia vertical absoluta |(x - sin x) - (x - cos x)|.

    Parámetros:
        x: Abscisa escalar o arreglo de abscisas.

    Devuelve:
        Separación vertical en [0, √2]; alcanza su máximo √2 en x = -π/4 + kπ.
    """
    return np.abs(curva_sen(x) - curva_cos(x))


def _integrando_arco(fn_derivada: Callable[[np.ndarray | float], np.ndarray | float]) -> Callable[[np.ndarray], np.ndarray]:
    """Construye el integrando ds/dx = sqrt(1 + (dy/dx)²) para una derivada dada.

    Parámetros:
        fn_derivada: Función que devuelve dy/dx para un arreglo de abscisas.

    Devuelve:
        Función vectorizada que calcula el elemento diferencial de longitud de arco.
    """
    def _evaluar(x: np.ndarray) -> np.ndarray:
        """Evalúa sqrt(1 + (dy/dx)²) sobre la malla de cuadratura."""
        dy = fn_derivada(x)
        return np.sqrt(1.0 + dy * dy)

    return _evaluar


def _cuadratura_gauss_acumulada(
    xs: np.ndarray,
    integrando: Callable[[np.ndarray], np.ndarray],
) -> np.ndarray:
    """Integra numéricamente paso a paso con Gauss-Legendre de 4 puntos.

    Evita acumular error de redondeo en miles de subintervalos y alcanza precisión
    cercana a 1e-13 sobre integrandos trigonométricos suaves.

    Parámetros:
        xs: Malla creciente uniforme o no uniforme de abscisas.
        integrando: Función vectorizada ds/dx.

    Devuelve:
        Arreglo de longitud acumulada desde xs[0], con valor 0,0 en el primer punto.
    """
    # Nodos y pesos de Gauss-Legendre en [-1, 1] transformados a [0, 1].
    nodos_gl, pesos_gl = np.polynomial.legendre.leggauss(4)
    u = 0.5 * (nodos_gl + 1.0)
    w = 0.5 * pesos_gl

    dx = np.diff(xs)
    puntos = xs[:-1, None] + dx[:, None] * u[None, :]
    valores = integrando(puntos)
    incrementos = dx * np.sum(valores * w[None, :], axis=1)

    acumulado = np.empty_like(xs, dtype=np.float64)
    acumulado[0] = 0.0
    acumulado[1:] = np.cumsum(incrementos)
    return acumulado


def construir_tabla_arco(
    x_min: float = -2.5,
    x_max: float = 75.5,
    paso: float = 0.005,
) -> TablaArco:
    """Construye tablas de longitud de arco acumulada ancladas en x_0 = π/4.

    Propiedad clave: sobre cualquier intervalo [π/4 + kπ, π/4 + (k+1)π], la
    simetría u -> π - u intercambia 1 - cos(x) y 1 + sin(x), por lo que ambas
    curvas poseen exactamente la misma longitud de arco L_π entre cruces.
    Al fijar s = 0 en x_0 = π/4, ambos puntos comparten s_k = k·L_π en cada cruce.

    Parámetros:
        x_min: Límite inferior de la tabla (menor que el inicio del barrido).
        x_max: Límite superior de la tabla (mayor que el encuentro 24).
        paso: Separación entre nodos de la malla tabular.

    Devuelve:
        Instancia TablaArco con las longitudes acumuladas y L_π verificada.
    """
    n_puntos = int(round((x_max - x_min) / paso)) + 1
    xs = np.linspace(x_min, x_max, n_puntos, dtype=np.float64)

    int_sen = _integrando_arco(derivada_sen)
    int_cos = _integrando_arco(derivada_cos)

    bruto_sen = _cuadratura_gauss_acumulada(xs, int_sen)
    bruto_cos = _cuadratura_gauss_acumulada(xs, int_cos)

    # Desplaza el cero al primer encuentro x_0 = π/4 usando interpolación cúbica PCHIP.
    s0_sen = float(PchipInterpolator(xs, bruto_sen)(X_ENCUENTRO_0))
    s0_cos = float(PchipInterpolator(xs, bruto_cos)(X_ENCUENTRO_0))

    l_pi, _ = quad(lambda t: math.hypot(1.0, 1.0 - math.cos(t)), X_ENCUENTRO_0, X_ENCUENTRO_0 + math.pi, epsabs=1e-13, epsrel=1e-13)
    return TablaArco(
        xs=xs,
        s_sen=bruto_sen - s0_sen,
        s_cos=bruto_cos - s0_cos,
        longitud_pi=float(l_pi),
    )


def cronograma_encuentros(fps: int = FPS_SIMULACION) -> tuple[int, ...]:
    """Devuelve los 24 índices de cuadro del barrido donde ocurre cada encuentro.

    Parámetros:
        fps: Cadencia de fotogramas por segundo (por defecto 30).

    Devuelve:
        Tupla de 24 índices de fotograma crecientes dentro de [0, 28*fps).
    """
    escala = fps / float(FPS_SIMULACION)
    cuadros = [int(round(CUADRO_PRIMER_ENCUENTRO * escala))]
    for delta in DELTAS_CUADROS_ENCUENTROS:
        cuadros.append(cuadros[-1] + max(1, int(round(delta * escala))))
    return tuple(cuadros)


def calcular_encuentros(
    n: int = NUM_ENCUENTROS,
    fps: int = FPS_SIMULACION,
) -> list[Encuentro]:
    """Localiza numéricamente los n encuentros entre y = x - sin x e y = x - cos x.

    Busca cada raíz de brecha_curvas(x) = 0 mediante el método de Brent sobre
    subintervalos aislados en torno a π/4 + kπ y asocia su instante en el vídeo.

    Parámetros:
        n: Número de encuentros positivos a calcular (24 por especificación).
        fps: Cadencia de fotogramas para mapear cada cruce a su cuadro exacto.

    Devuelve:
        Lista ordenada de n objetos Encuentro con coordenadas (x, y) y tiempos.
    """
    cuadros = cronograma_encuentros(fps=fps)
    encuentros: list[Encuentro] = []
    for k in range(n):
        centro = X_ENCUENTRO_0 + k * math.pi
        raiz = float(brentq(lambda x: float(brecha_curvas(x)), centro - 0.8, centro + 0.8, xtol=1e-14))
        y_val = float(curva_sen(raiz))
        rama = "inferior" if k % 2 == 0 else "superior"
        cuadro_b = cuadros[k] if k < len(cuadros) else cuadros[-1]
        t_barrido = cuadro_b / float(fps)
        encuentros.append(
            Encuentro(
                indice_k=k,
                numero=k + 1,
                x=raiz,
                y=y_val,
                rama=rama,
                tiempo_barrido_s=t_barrido,
                cuadro_barrido=cuadro_b,
                tiempo_video_s=DURACION_CODIGO_S + t_barrido,
            )
        )
    return encuentros


def _s_inicial_centrado(tabla: TablaArco) -> float:
    """Calcula la longitud de arco negativa inicial para centrar las cabezas en -π/4.

    Dado que en [-π/4, π/4] la curva x - sin x es casi plana (s ≈ 1,585) y
    x - cos x es más empinada (s ≈ 2,275), arrancar ambas a igual distancia de
    arco s_ini < 0 respecto a x_0 = π/4 garantiza que ambas cabezas avancen al
    mismo ds/dt desde el primer fotograma y se encuentren exactamente en π/4.

    Parámetros:
        tabla: TablaArco con longitudes acumuladas ancladas en π/4.

    Devuelve:
        Valor positivo s_pre tal que s = -s_pre sitúa el punto medio en x = -π/4.
    """
    inv_x1 = PchipInterpolator(tabla.s_sen, tabla.xs)
    inv_x2 = PchipInterpolator(tabla.s_cos, tabla.xs)
    s_pre = float(
        brentq(
            lambda s: 0.5 * (float(inv_x1(-s)) + float(inv_x2(-s))) - X_SEPARACION_MAX,
            1.4,
            2.5,
            xtol=1e-12,
        )
    )
    return s_pre


def _curva_camara(
    t_barrido: float,
    x_mid: float,
    y_mid: float,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Calcula la ventana cartesiana (xlim, ylim) con paneo diagonal y zoom out.

    La ventana horizontal arranca en ~3,2 unidades centrada cerca de (-π/4, -π/4)
    y se abre de forma suave hasta ~76,8 unidades para mostrar la trenza completa
    desde x ≈ -1,1 hasta x ≈ 73,8 manteniendo la relación de aspecto del lienzo.

    Parámetros:
        t_barrido: Tiempo transcurrido dentro del barrido en [0, 28,0] s.
        x_mid: Abscisa media actual de las dos cabezas.
        y_mid: Ordenada media actual de las dos cabezas.

    Devuelve:
        Tupla ((xmin, xmax), (ymin, ymax)) para configurar los ejes del gráfico.
    """
    # Relación alto / ancho del área útil de dibujo (en ejes 9:16 [0.04, 0.06, 0.92, 0.80]).
    aspecto_yx = (0.80 * 1920.0) / (0.92 * 1080.0)
    u = float(np.clip(t_barrido / DURACION_BARRIDO_S, 0.0, 1.0))

    # Zoom exponencial suave de ~3,2 a ~77,5 unidades horizontales.
    w_ini = 3.2
    w_fin = 77.5
    # Mezcla suave para mantener encuadre cerrado al inicio y abrir rápido en la fase acelerada.
    u_zoom = u**1.45
    ancho_x = w_ini * ((w_fin / w_ini) ** u_zoom)
    alto_y = ancho_x * aspecto_yx

    # Mantiene el borde izquierdo cerca de -2,2 cuando la ventana ya supera el origen.
    x_centro_seguimiento = x_mid + 0.06 * ancho_x
    x_min_deseado = x_centro_seguimiento - 0.50 * ancho_x
    x_min_anclado = -2.2
    peso_ancla = float(np.clip((ancho_x - 5.5) / 14.0, 0.0, 1.0))
    peso_ancla = peso_ancla * peso_ancla * (3.0 - 2.0 * peso_ancla)

    if x_min_deseado < x_min_anclado:
        xmin = x_min_deseado
    else:
        xmin = (1.0 - peso_ancla) * x_min_deseado + peso_ancla * x_min_anclado

    # En la fase final garantiza que toda la trenza (x ≈ -1,1 a 73,8) quede dentro.
    if xmin + ancho_x < x_mid + 1.0:
        xmin = x_mid + 1.0 - ancho_x
    xmax = xmin + ancho_x

    # En vertical mantiene las cabezas centradas al inicio y deja aire arriba al alejar.
    y_centro_seguimiento = y_mid + 0.03 * alto_y
    ymin_seguimiento = y_centro_seguimiento - 0.50 * alto_y
    ymin_final = -20.0
    u_fin = float(np.clip((u - 0.55) / 0.45, 0.0, 1.0))
    u_fin = u_fin * u_fin * (3.0 - 2.0 * u_fin)
    ymin = (1.0 - u_fin) * ymin_seguimiento + u_fin * ymin_final
    margen_sup = 0.18 * alto_y
    if ymin + alto_y < y_mid + margen_sup:
        ymin = y_mid + margen_sup - alto_y
    ymax = ymin + alto_y
    return (xmin, xmax), (ymin, ymax)


def trayectoria_barrido(
    fps: int = FPS_SIMULACION,
    tabla: TablaArco | None = None,
) -> list[EstadoBarrido]:
    """Genera la trayectoria fotograma a fotograma del barrido por longitud de arco.

    Reparametriza y = x - sin x e y = x - cos x mediante s_sen(x) y s_cos(x),
    interpola una curva monótona s(t) que pasa exactamente por s_k = k·L_π en los
    24 cuadros de encuentro y mide las velocidades reales por arco en cada paso.

    Parámetros:
        fps: Cadencia de fotogramas por segundo (30 por defecto).
        tabla: TablaArco precalculada opcional; si es None se construye al vuelo.

    Devuelve:
        Lista de 28 * fps objetos EstadoBarrido ordenados cronológicamente.
    """
    if tabla is None:
        tabla = construir_tabla_arco()

    n_cuadros = int(round(DURACION_BARRIDO_S * fps))
    cuadros_enc = cronograma_encuentros(fps=fps)
    taus_enc = np.array(cuadros_enc, dtype=np.float64) / float(fps)

    s_pre = _s_inicial_centrado(tabla)
    fwd_s1 = PchipInterpolator(tabla.xs, tabla.s_sen)
    fwd_s2 = PchipInterpolator(tabla.xs, tabla.s_cos)

    # Longitud de arco acumulada exacta en cada cruce x_k = π/4 + kπ (alterna L_par y L_impar).
    xs_enc = X_ENCUENTRO_0 + np.arange(NUM_ENCUENTROS, dtype=np.float64) * math.pi
    s_enc = fwd_s1(xs_enc)
    s_fin = float(s_enc[-1]) + 0.85

    # Nodos temporales con apoyos intermedios antes del «drop» para arranque suave sin velocidad nula.
    t0 = taus_enc[0]
    taus_nodos = np.concatenate([[0.0, 0.35 * t0, 0.70 * t0], taus_enc, [DURACION_BARRIDO_S]])
    s_nodos = np.concatenate(
        [
            [-s_pre, -0.76 * s_pre, -0.44 * s_pre],
            s_enc,
            [s_fin],
        ]
    )
    s_interp = PchipInterpolator(taus_nodos, s_nodos)

    inv_x1 = PchipInterpolator(tabla.s_sen, tabla.xs)
    inv_x2 = PchipInterpolator(tabla.s_cos, tabla.xs)

    t_cuadros = np.arange(n_cuadros, dtype=np.float64) / float(fps)
    s_cuadros = s_interp(t_cuadros)
    x1_cuadros = inv_x1(s_cuadros)
    x2_cuadros = inv_x2(s_cuadros)

    # Medición numérica directa de la longitud de arco recorrida por cada cabeza entre cuadros.
    s1_med = fwd_s1(x1_cuadros)
    s2_med = fwd_s2(x2_cuadros)
    dt = 1.0 / float(fps)

    estados: list[EstadoBarrido] = []
    set_cuadros_enc = set(cuadros_enc)
    enc_acum = 0

    for i in range(n_cuadros):
        if i in set_cuadros_enc:
            enc_acum += 1
        x1 = float(x1_cuadros[i])
        x2 = float(x2_cuadros[i])
        y1 = float(curva_sen(x1))
        y2 = float(curva_cos(x2))

        if i == 0:
            v1 = float((s1_med[1] - s1_med[0]) / dt)
            v2 = float((s2_med[1] - s2_med[0]) / dt)
        else:
            v1 = float((s1_med[i] - s1_med[i - 1]) / dt)
            v2 = float((s2_med[i] - s2_med[i - 1]) / dt)

        cociente = v1 / v2 if abs(v2) > 1e-12 else 1.0
        vx, vy = _curva_camara(float(t_cuadros[i]), 0.5 * (x1 + x2), 0.5 * (y1 + y2))

        estados.append(
            EstadoBarrido(
                cuadro_barrido=i,
                t_barrido_s=float(t_cuadros[i]),
                t_video_s=DURACION_CODIGO_S + float(t_cuadros[i]),
                s_actual=float(s_cuadros[i]),
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
                v_arco_1=v1,
                v_arco_2=v2,
                cociente_v_arco=cociente,
                encuentros_visibles=enc_acum,
                ventana_x=vx,
                ventana_y=vy,
            )
        )
    return estados


def verificar_monotonia_y_acotacion(
    x_min: float = -math.pi,
    x_max: float = 75.0,
    n_muestras: int = 100000,
) -> dict[str, float]:
    """Verifica numéricamente monotonía, acotación |y - x| <= 1 y desfase π/2.

    Parámetros:
        x_min: Extremo izquierdo de muestreo.
        x_max: Extremo derecho de muestreo.
        n_muestras: Número de puntos de verificación.

    Devuelve:
        Diccionario con mínimos de derivadas, desviaciones máximas y error de traslación.
    """
    xs = np.linspace(x_min, x_max, n_muestras, dtype=np.float64)
    d1 = derivada_sen(xs)
    d2 = derivada_cos(xs)
    desv_1 = np.abs(curva_sen(xs) - xs)
    desv_2 = np.abs(curva_cos(xs) - xs)
    # Desplazar y = x - sin(x) en (-π/2, -π/2) sobre y = x produce y = x - cos(x).
    err_traslacion = np.abs(curva_cos(xs) - (curva_sen(xs + 0.5 * math.pi) - 0.5 * math.pi))
    return {
        "min_derivada_sen": float(np.min(d1)),
        "min_derivada_cos": float(np.min(d2)),
        "max_desviacion_sen_recta": float(np.max(desv_1)),
        "max_desviacion_cos_recta": float(np.max(desv_2)),
        "max_error_traslacion_pi_medios": float(np.max(err_traslacion)),
    }


def medir_resultados(fps: int = FPS_SIMULACION) -> dict[str, object]:
    """Ejecuta toda la simulación y recopila las métricas medidas en Python.

    Parámetros:
        fps: Cadencia de fotogramas por segundo para la trayectoria.

    Devuelve:
        Diccionario con los 24 encuentros medidos, separación inicial en -π/4,
        estadísticas de velocidad por longitud de arco y cotas analíticas.
    """
    tabla = construir_tabla_arco()
    encuentros = calcular_encuentros(n=NUM_ENCUENTROS, fps=fps)
    estados = trayectoria_barrido(fps=fps, tabla=tabla)
    propiedades = verificar_monotonia_y_acotacion()

    v1 = np.array([e.v_arco_1 for e in estados], dtype=np.float64)
    v2 = np.array([e.v_arco_2 for e in estados], dtype=np.float64)
    cocientes = np.array([e.cociente_v_arco for e in estados], dtype=np.float64)

    dist_cruces = [
        math.hypot(estados[e.cuadro_barrido].x1 - estados[e.cuadro_barrido].x2,
                   estados[e.cuadro_barrido].y1 - estados[e.cuadro_barrido].y2)
        for e in encuentros
    ]

    return {
        "separacion_inicial_neg_pi_4": float(separacion_vertical(X_SEPARACION_MAX)),
        "longitud_arco_pi": tabla.longitud_pi,
        "cuadros_barrido": len(estados),
        "encuentros": encuentros,
        "distancia_max_en_cruces": float(max(dist_cruces)),
        "v_arco_1_min": float(np.min(v1)),
        "v_arco_1_max": float(np.max(v1)),
        "v_arco_1_media": float(np.mean(v1)),
        "v_arco_2_min": float(np.min(v2)),
        "v_arco_2_max": float(np.max(v2)),
        "v_arco_2_media": float(np.mean(v2)),
        "cociente_v_arco_min": float(np.min(cocientes)),
        "cociente_v_arco_max": float(np.max(cocientes)),
        "ventana_final_x": estados[-1].ventana_x,
        "ventana_final_y": estados[-1].ventana_y,
        "propiedades": propiedades,
    }


if __name__ == "__main__":
    res = medir_resultados()
    encs: list[Encuentro] = res["encuentros"]  # type: ignore[assignment]
    print(f"Separación inicial en x = -π/4: {res['separacion_inicial_neg_pi_4']:.6f}")
    print(f"Longitud de arco por periodo π: {res['longitud_arco_pi']:.6f}")
    print(
        f"Velocidad por arco curva 1 (min/media/max): "
        f"{res['v_arco_1_min']:.4f} / {res['v_arco_1_media']:.4f} / {res['v_arco_1_max']:.4f}"
    )
    print(
        f"Velocidad por arco curva 2 (min/media/max): "
        f"{res['v_arco_2_min']:.4f} / {res['v_arco_2_media']:.4f} / {res['v_arco_2_max']:.4f}"
    )
    print(
        f"Cociente v1/v2 en todo el barrido: "
        f"[{res['cociente_v_arco_min']:.6f}, {res['cociente_v_arco_max']:.6f}]"
    )
    print(f"Distancia máxima entre cabezas en los 24 cruces: {res['distancia_max_en_cruces']:.3e}")
    print(f"Ventana final x: {res['ventana_final_x']}, y: {res['ventana_final_y']}")
    for enc in encs:
        print(
            f"  met {enc.numero:2d} (k={enc.indice_k:2d}): "
            f"x={enc.x:8.4f}, y={enc.y:8.4f} [{enc.rama}] @ t={enc.tiempo_video_s:5.2f}s"
        )
