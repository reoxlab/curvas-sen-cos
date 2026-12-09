"""Renderizador del vídeo vertical 9:16 v1.1.0 (45,0 s, 1080x1920, 30 fps) para Reox Lab.

Implementa el esqueleto maestro de 7 escenas en español:
    0–3 s   Gancho: trenza en movimiento desde t=0 + pregunta en 1 línea (sin código)
    3–10 s  Referencia: separación inicial √2 ≈ 1,414 y primer encuentro «on the drop» (met 1)
   10–20 s  Cambio: ritmo acelerado, zoom continuo y cruces alternos en y = x ± 1/√2 (sin trazar rectas)
   20–24 s  Núcleo técnico: fragmento fijo de 4 líneas reales de simulacion.py sobre el barrido
   24–36 s  Contraste: fase rápida hasta «met 24» (x ≈ 73,04) con leyenda fija arriba a la izquierda
   36–42 s  Veredicto: respuesta con las cifras medidas en Python (una cifra por plano)
   42–45 s  Tarjeta final única en fondo vino #80001E (sin pie de crédito ni mención de audio)
"""

from __future__ import annotations

from functools import lru_cache
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
import matplotlib.patheffects as pe
from matplotlib.patches import Circle, FancyBboxPatch
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Token

from audio import generar_musica_cc0
from simulacion import (
    DURACION_VIDEO_S,
    FPS_SIMULACION,
    NUM_ENCUENTROS,
    X_SEPARACION_MAX,
    Encuentro,
    EstadoBarrido,
    calcular_encuentros,
    curva_cos,
    curva_sen,
    inicio_trazo_centrado,
    medir_resultados,
    trayectoria_barrido,
)


BASE = Path(__file__).resolve().parent
RUTAS_LOGO = (
    BASE / "assets/logo-v2.png",
    Path("/home/rixuko/logo-v2.png"),
)
RUTA_VIDEO = BASE / "video/curvas-sen-cos-9x16-v110.mp4"
RUTA_CODIGO = BASE / "simulacion.py"
FUENTE_MONO_NEGRITA = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

ANCHO = 1080
ALTO = 1920
FPS = FPS_SIMULACION
TOTAL_FOTOGRAMAS = int(round(DURACION_VIDEO_S * FPS))

# Fronteras temporales del esqueleto maestro (en segundos).
T_GANCHO_FIN = 3.0
T_REFERENCIA_FIN = 10.0
T_CAMBIO_FIN = 20.0
T_NUCLEO_FIN = 24.0
T_CONTRASTE_FIN = 36.0
T_VEREDICTO_FIN = 42.0

# Rectángulo normalizado [left, bottom, width, height] del eje principal de simulación.
CAJA_EJES_SIMULACION = [0.056, 0.172, 0.888, 0.635]
CAJA_EJES_VEREDICTO = [0.080, 0.455, 0.850, 0.345]

# Paleta de colores Reox Lab + alto contraste para gráficas.
FONDO_GENERAL = "#050609"
FONDO_GRAFICA = "#0B0B0B"
FONDO_PANEL = "#0B1120"
VINO_TARJETA = "#80001E"
REJILLA_GRIS = "#1E2025"
EJE_GRIS = "#6A7382"
BORDE_ORO = "#CCA757"
ORO_BRILLANTE = "#FFD166"
BORDE_PANEL = "#2A3650"
CREMA_TITULO = "#F5ECD7"
GRIS_TEXTO = "#CBD5E1"

COLOR_SEN = "#7AC3B0"     # Verde menta / turquesa para y = x - sin x
COLOR_COS = "#E87A5C"     # Coral / salmón para y = x - cos x y contador «met N»
COLOR_BLANCO = "#FFFFFF"  # Punto permanente en cada encuentro
COLOR_ANILLO = "#B4BCC8"  # Anillo gris expansivo que se desvanece

TITULO_CABECERA = "Dos curvas, 24 encuentros"
SUBTITULO_CABECERA = "y = x − sin x  vs  y = x − cos x  ·  longitud de arco"
TEXTO_PASTILLA = "Simulado con Python"


def formatear_decimal(valor: float, decimales: int = 4) -> str:
    """Formatea un número real usando coma decimal española.

    Parámetros:
        valor: Número real a representar.
        decimales: Cantidad de cifras decimales tras la coma.

    Devuelve:
        Cadena con coma decimal (por ejemplo: '73,0420').
    """
    return f"{valor:.{decimales}f}".replace(".", ",")


@lru_cache(maxsize=4)
def cargar_logo(tamano: int = 120) -> np.ndarray:
    """Carga el logotipo v2 gráfico y aplica una máscara de esquinas redondeadas.

    Parámetros:
        tamano: Tamaño cuadrado en píxeles de la imagen normalizada.

    Devuelve:
        Arreglo RGBA uint8 (tamano, tamano, 4) listo para OffsetImage.
    """
    ruta_logo = next((p for p in RUTAS_LOGO if p.is_file()), None)
    if ruta_logo is None:
        raise FileNotFoundError(f"No se encontró logo-v2.png en {RUTAS_LOGO}")
    img = (
        Image.open(ruta_logo)
        .convert("RGBA")
        .resize((tamano, tamano), Image.Resampling.LANCZOS)
    )
    mascara = Image.new("L", img.size, 0)
    dib = ImageDraw.Draw(mascara)
    radio = max(10, int(round(tamano * 0.16)))
    dib.rounded_rectangle((0, 0, tamano - 1, tamano - 1), radius=radio, fill=255)
    img.putalpha(mascara)
    return np.asarray(img)


def _color_token(tipo: object) -> str:
    """Asigna un color legible de alto contraste a cada token léxico de Python.

    Parámetros:
        tipo: Tipo de token emitido por Pygments PythonLexer.

    Devuelve:
        Color hexadecimal '#RRGGBB' optimizado para fondo azul oscuro.
    """
    if tipo in Token.Comment:
        return "#8DA2C0"
    if tipo in Token.Keyword:
        return "#C792EA"
    if tipo in Token.Literal.String:
        return "#ECC48D"
    if tipo in Token.Literal.Number:
        return "#F78C6C"
    if tipo in Token.Name.Function or tipo in Token.Name.Class:
        return "#82AAFF"
    if tipo in Token.Operator:
        return "#89DDFF"
    if tipo in Token.Name.Builtin:
        return "#FFCB6B"
    return "#F4F6F8"


@lru_cache(maxsize=1)
def extraer_fragmento_codigo() -> list[tuple[int, str, list[tuple[str, str]]]]:
    """Extrae 4 líneas reales consecutivas de brecha_y_cruce() en simulacion.py.

    Devuelve:
        Lista de tuplas (num_linea, texto_linea, [(fragmento, color_hex), ...])
        con longitud <= 42 caracteres por línea para mostrar sin recortes.
    """
    lineas = RUTA_CODIGO.read_text(encoding="utf-8").splitlines()
    inicio = next(
        (idx for idx, lin in enumerate(lineas) if lin.startswith("def brecha_y_cruce(")),
        None,
    )
    if inicio is None:
        raise RuntimeError("No se encontró 'def brecha_y_cruce(' en simulacion.py")

    indices: list[int] = []
    en_docstring = False
    for idx in range(inicio + 1, min(inicio + 20, len(lineas))):
        texto = lineas[idx]
        limpio = texto.strip()
        if limpio.startswith('"""'):
            if limpio.count('"""') == 1:
                en_docstring = not en_docstring
            continue
        if en_docstring or not limpio:
            continue
        indices.append(idx)
        if len(indices) == 4:
            break

    if len(indices) != 4:
        raise RuntimeError("No se pudieron extraer 4 líneas reales de brecha_y_cruce()")

    lexer = PythonLexer()
    salida: list[tuple[int, str, list[tuple[str, str]]]] = []
    for idx in indices:
        raw = lineas[idx].rstrip()
        texto = raw[4:] if raw.startswith("    ") else raw
        if len(texto) > 42:
            raise RuntimeError(f"Línea {idx + 1} excede 42 caracteres: {texto!r}")
        tokens: list[tuple[str, str]] = []
        for tipo, frag in lex(texto, lexer):
            parte = frag.replace("\n", "")
            if parte:
                tokens.append((parte, _color_token(tipo)))
        salida.append((idx + 1, texto, tokens))
    return salida


@lru_cache(maxsize=1)
def pre_renderizar_fragmento_codigo() -> np.ndarray:
    """Rasteriza con Pillow el fragmento fijo de 4 líneas reales de simulacion.py.

    Devuelve:
        Arreglo RGBA uint8 con alineación monoespaciada exacta y resaltado
        sintáctico Pygments para el núcleo técnico de 20 a 24 s.
    """
    fragmento = extraer_fragmento_codigo()
    fuente_cod = ImageFont.truetype(FUENTE_MONO_NEGRITA, 28)
    fuente_num = ImageFont.truetype(FUENTE_MONO_NEGRITA, 24)
    ancho_px, alto_px = 910, 275
    lienzo = Image.new("RGBA", (ancho_px, alto_px), (10, 17, 34, 0))
    dib = ImageDraw.Draw(lienzo)

    y_ini = 18
    paso_y = 62
    for fila_idx, (num_linea, _texto, tokens) in enumerate(fragmento):
        y_fila = y_ini + fila_idx * paso_y
        dib.text((14, y_fila + 3), f"{num_linea:3d}", fill="#7386A6", font=fuente_num)
        x_cur = 92.0
        for parte, color_hex in tokens:
            dib.text((x_cur, y_fila), parte, fill=color_hex, font=fuente_cod)
            x_cur += fuente_cod.getlength(parte)
    return np.asarray(lienzo)


@lru_cache(maxsize=1)
def _curvas_densas() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Precalcula muestras densas de y = x - sin x e y = x - cos x para trazado rápido.

    Devuelve:
        Tupla (xs, y_sen, y_cos, xs_base) muestreada cada 0,008 radianes en [-2,0, 75,0].
    """
    xs = np.linspace(-2.0, 75.0, 9626, dtype=np.float64)
    return xs, curva_sen(xs), curva_cos(xs), xs


def _paso_ticks(span: float) -> float:
    """Selecciona un paso limpio para la rejilla cartesiana según el zoom actual.

    Parámetros:
        span: Amplitud total visible del eje horizontal.

    Devuelve:
        Paso de rejilla adecuado (0,5, 1, 2, 5, 10 o 20) sin saturar los ejes.
    """
    if span <= 4.5:
        return 0.5
    if span <= 9.5:
        return 1.0
    if span <= 19.0:
        return 2.0
    if span <= 42.0:
        return 5.0
    if span <= 85.0:
        return 10.0
    return 20.0


def _dibujar_cabecera_y_pastilla(ax_ui: object, logo_arr: np.ndarray) -> None:
    """Dibuja la cabecera fija (logo v2, REOX LAB, título) y pastilla bajo cabecera.

    Parámetros:
        ax_ui: Eje transparente en coordenadas normalizadas [0, 1].
        logo_arr: Arreglo RGBA del logotipo assets/logo-v2.png.

    Notas:
        La pastilla 'Simulado con Python' se ubica en y_px ≈ 136-184 (bajo la
        cabecera, nunca en el pie) para dejar libres las zonas seguras inferiores.
    """
    cabecera = FancyBboxPatch(
        (0.036, 0.935),
        0.928,
        0.048,
        boxstyle="round,pad=0.0,rounding_size=0.015",
        facecolor="#0A101E",
        edgecolor=BORDE_ORO,
        linewidth=2.2,
        zorder=20,
    )
    ax_ui.add_patch(cabecera)

    oi = OffsetImage(logo_arr, zoom=0.45)
    ab = AnnotationBbox(
        oi,
        (0.078, 0.959),
        frameon=False,
        xycoords=ax_ui.transAxes,
        zorder=25,
    )
    ax_ui.add_artist(ab)

    ax_ui.text(
        0.128,
        0.968,
        "REOX LAB",
        color=ORO_BRILLANTE,
        fontsize=17.5,
        fontfamily="sans-serif",
        fontweight="bold",
        va="center",
        ha="left",
        zorder=25,
    )
    ax_ui.text(
        0.278,
        0.968,
        f"·  {TITULO_CABECERA}",
        color=CREMA_TITULO,
        fontsize=19.0,
        fontfamily="serif",
        fontweight="bold",
        va="center",
        ha="left",
        zorder=25,
    )
    ax_ui.text(
        0.128,
        0.946,
        SUBTITULO_CABECERA,
        color="#DFC482",
        fontsize=14.0,
        fontfamily="sans-serif",
        va="center",
        ha="left",
        zorder=25,
    )

    # Pastilla obligatoria bajo la cabecera (y_px ≈ 136-184, nunca en el pie).
    pastilla = FancyBboxPatch(
        (0.036, 0.904),
        0.312,
        0.025,
        boxstyle="round,pad=0.0,rounding_size=0.012",
        facecolor="#10192D",
        edgecolor=BORDE_ORO,
        linewidth=1.8,
        zorder=20,
    )
    ax_ui.add_patch(pastilla)
    ax_ui.text(
        0.192,
        0.9165,
        TEXTO_PASTILLA,
        color=COLOR_BLANCO,
        fontsize=14.5,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=25,
    )


def _banner_escena(
    t_video: float,
    estado: EstadoBarrido,
) -> tuple[str, str, str, float]:
    """Devuelve titular, subtítulo, color y tamaño para cada plano de las escenas 1–5.

    Parámetros:
        t_video: Tiempo transcurrido del vídeo en [0, 36) s.
        estado: EstadoBarrido actual para sincronizar titulares con met 1 y met 24.

    Devuelve:
        Tupla (titular, subtitulo, color_hex, fontsize) con una cifra principal por plano.
    """
    if t_video < T_GANCHO_FIN:
        return (
            "¿Cuántas veces se encuentran dos curvas?",
            "y = x − sin x  e  y = x − cos x  en movimiento",
            ORO_BRILLANTE,
            21.5,
        )
    if t_video < 5.0:
        return (
            "Separación inicial máxima: √2 ≈ 1,414",
            "En x = −π/4 arrancan lo más lejos posible",
            COLOR_SEN,
            21.5,
        )
    if t_video < T_REFERENCIA_FIN:
        return (
            "Primer encuentro: x = π/4 ≈ 0,785",
            "«On the drop»  ·  el contador marca met 1",
            COLOR_COS,
            22.0,
        )
    if t_video < 15.0:
        return (
            "El ritmo acelera cada Δx = π",
            "Misma velocidad por longitud de arco sobre cada curva",
            CREMA_TITULO,
            22.5,
        )
    if t_video < T_CAMBIO_FIN:
        return (
            "Cruces alternos en y = x ± 1/√2",
            "k par: y = x − 1/√2  ·  k impar: y = x + 1/√2 (rectas sin trazar)",
            ORO_BRILLANTE,
            22.0,
        )
    if t_video < T_NUCLEO_FIN:
        return (
            "Núcleo técnico en Python",
            "Fragmento fijo real de simulacion.py sobre el barrido",
            ORO_BRILLANTE,
            22.5,
        )
    if estado.encuentros_visibles < NUM_ENCUENTROS:
        return (
            "Fase rápida hasta met 24",
            "Cociente de velocidades por arco v₁ / v₂ = 1,0000",
            COLOR_COS,
            22.5,
        )
    return (
        "¡24 encuentros!  x₂₃ ≈ 73,04",
        "Trenza completa con los 24 cruces  ·  met 24",
        ORO_BRILLANTE,
        22.5,
    )


def _dibujar_trenza(
    fig: Figure,
    estado: EstadoBarrido,
    encuentros: list[Encuentro],
    x1_ini: float,
    x2_ini: float,
    posicion_axes: list[float],
    t_video: float,
    mostrar_separacion_inicial: bool = False,
) -> None:
    """Dibuja la gráfica cartesiana de la trenza y = x - sin x e y = x - cos x.

    No traza las rectas auxiliares y = x ni y = x ± 1/√2 (fiel al original y a
    la especificación). Muestra puntos blancos permanentes y anillos grises
    expansivos en cada encuentro, contador «met N» en coral arriba a la derecha
    y etiquetas que pasan de seguir las cabezas a leyenda fija arriba a la izquierda.

    Parámetros:
        fig: Figura de Matplotlib donde montar el área cartesiana.
        estado: EstadoBarrido del cuadro actual (posiciones, cámara y met N).
        encuentros: Lista completa de los 24 encuentros con sus tiempos y coords.
        x1_ini: Abscisa inicial del rastro de y = x - sin x en x_medio = -π/4.
        x2_ini: Abscisa inicial del rastro de y = x - cos x en x_medio = -π/4.
        posicion_axes: Rectángulo normalizado [left, bottom, width, height].
        t_video: Instante del vídeo en segundos.
        mostrar_separacion_inicial: Resalta la brecha inicial √2 en x = -π/4 (3–5 s).
    """
    ax = fig.add_axes(posicion_axes, zorder=6)
    ax.set_facecolor(FONDO_GRAFICA)

    xmin, xmax = estado.ventana_x
    ymin, ymax = estado.ventana_y
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)

    # Rejilla fina gris oscuro y ejes x = 0 e y = 0 más claros cuando están en ventana.
    span_x = xmax - xmin
    paso = _paso_ticks(span_x)
    x_ticks = np.arange(math.floor(xmin / paso) * paso, xmax + 0.5 * paso, paso)
    y_ticks = np.arange(math.floor(ymin / paso) * paso, ymax + 0.5 * paso, paso)

    for xv in x_ticks:
        if xmin <= xv <= xmax:
            es_eje = abs(xv) < 1e-6
            ax.axvline(
                xv,
                color=EJE_GRIS if es_eje else REJILLA_GRIS,
                linewidth=1.4 if es_eje else 0.75,
                alpha=0.85 if es_eje else 0.75,
                zorder=1,
            )
    for yv in y_ticks:
        if ymin <= yv <= ymax:
            es_eje = abs(yv) < 1e-6
            ax.axhline(
                yv,
                color=EJE_GRIS if es_eje else REJILLA_GRIS,
                linewidth=1.4 if es_eje else 0.75,
                alpha=0.85 if es_eje else 0.75,
                zorder=1,
            )

    ax.set_xticks([])
    ax.set_yticks([])
    for lado in ax.spines.values():
        lado.set_visible(False)

    # Rastro permanente de ambas curvas desde x_ini hasta la posición actual de cada cabeza.
    xs_d, y_sen_d, y_cos_d, _ = _curvas_densas()
    m1 = (xs_d >= x1_ini) & (xs_d <= estado.x1)
    xs_t1 = np.concatenate([[x1_ini], xs_d[m1], [estado.x1]])
    ys_t1 = np.concatenate([[float(curva_sen(x1_ini))], y_sen_d[m1], [estado.y1]])

    m2 = (xs_d >= x2_ini) & (xs_d <= estado.x2)
    xs_t2 = np.concatenate([[x2_ini], xs_d[m2], [estado.x2]])
    ys_t2 = np.concatenate([[float(curva_cos(x2_ini))], y_cos_d[m2], [estado.y2]])

    ax.plot(xs_t1, ys_t1, color=COLOR_SEN, linewidth=2.8, solid_capstyle="round", zorder=4)
    ax.plot(xs_t2, ys_t2, color=COLOR_COS, linewidth=2.8, solid_capstyle="round", zorder=4)

    # Cota vertical temporal de la brecha inicial √2 en x = -π/4 durante Referencia (3-5 s).
    if mostrar_separacion_inicial:
        y_inf = float(curva_cos(X_SEPARACION_MAX))
        y_sup = float(curva_sen(X_SEPARACION_MAX))
        ax.plot(
            [X_SEPARACION_MAX, X_SEPARACION_MAX],
            [y_inf, y_sup],
            color=ORO_BRILLANTE,
            linestyle="--",
            linewidth=2.2,
            alpha=0.90,
            zorder=6,
        )
        ax.plot([X_SEPARACION_MAX - 0.08, X_SEPARACION_MAX + 0.08], [y_inf, y_inf], color=ORO_BRILLANTE, linewidth=2.2, zorder=6)
        ax.plot([X_SEPARACION_MAX - 0.08, X_SEPARACION_MAX + 0.08], [y_sup, y_sup], color=ORO_BRILLANTE, linewidth=2.2, zorder=6)
        ax.text(
            X_SEPARACION_MAX - 0.14,
            0.5 * (y_inf + y_sup),
            "√2 ≈ 1,414",
            color=ORO_BRILLANTE,
            fontsize=17,
            fontweight="bold",
            va="center",
            ha="right",
            path_effects=[pe.withStroke(linewidth=3.5, foreground=FONDO_GRAFICA)],
            zorder=13,
        )

    # Puntos blancos permanentes en ventana + anillos grises expansivos en cada cruce.
    tam_punto_cruce = float(np.clip(7.5 - 0.030 * span_x, 4.8, 7.5))
    for enc in encuentros:
        if enc.cuadro_barrido > estado.cuadro_barrido:
            break
        if xmin - 0.5 <= enc.x <= xmax + 0.5 and ymin - 0.5 <= enc.y <= ymax + 0.5:
            ax.plot(
                enc.x,
                enc.y,
                marker="o",
                markersize=tam_punto_cruce,
                color=COLOR_BLANCO,
                markeredgewidth=0.0,
                zorder=8,
            )
            dt_anillo = estado.t_barrido_s - enc.tiempo_barrido_s
            if 0.0 <= dt_anillo <= 0.85:
                prog_a = dt_anillo / 0.85
                radio_a = span_x * (0.014 + 0.055 * (prog_a**0.75))
                alpha_a = 0.88 * ((1.0 - prog_a) ** 1.35)
                anillo = Circle(
                    (enc.x, enc.y),
                    radius=radio_a,
                    fill=False,
                    edgecolor=COLOR_ANILLO,
                    linewidth=2.0 * (1.0 - 0.45 * prog_a),
                    alpha=alpha_a,
                    zorder=7,
                )
                ax.add_patch(anillo)

    # Cabezas sólidas activas con halo sutil de contraste.
    ax.plot(estado.x1, estado.y1, marker="o", markersize=11.5, color=COLOR_SEN, alpha=0.28, zorder=9)
    ax.plot(estado.x1, estado.y1, marker="o", markersize=7.4, color=COLOR_SEN, zorder=10)
    ax.plot(estado.x2, estado.y2, marker="o", markersize=11.5, color=COLOR_COS, alpha=0.28, zorder=9)
    ax.plot(estado.x2, estado.y2, marker="o", markersize=7.4, color=COLOR_COS, zorder=10)

    # Contador «met N» arriba a la derecha en coral (#E87A5C).
    ax.text(
        0.955,
        0.945,
        f"met {estado.encuentros_visibles}",
        transform=ax.transAxes,
        color=COLOR_COS,
        fontsize=28,
        fontweight="bold",
        va="top",
        ha="right",
        path_effects=[pe.withStroke(linewidth=4.0, foreground=FONDO_GRAFICA)],
        zorder=15,
    )

    # Etiquetas pegadas a las cabezas al principio (~hasta met 8, ocultas en núcleo 20-24 s).
    n_met = estado.encuentros_visibles
    if n_met <= 7:
        alpha_etiq = 1.0
    elif n_met == 8:
        t7 = encuentros[6].tiempo_barrido_s
        t8 = encuentros[7].tiempo_barrido_s
        alpha_etiq = max(0.0, 1.0 - (estado.t_barrido_s - t7) / max(t8 - t7, 0.2))
    else:
        alpha_etiq = 0.0

    if alpha_etiq > 0.02 and t_video < T_CAMBIO_FIN:
        dy_off = 0.036 * (ymax - ymin)
        dx_off = 0.045 * span_x
        arriba_1 = estado.y1 >= estado.y2
        y_off_1 = dy_off if arriba_1 else -dy_off
        y_off_2 = -dy_off if arriba_1 else dy_off
        x_lbl_1 = float(np.clip(estado.x1 - 0.4 * dx_off, xmin + 0.24 * span_x, xmax - 0.24 * span_x))
        x_lbl_2 = float(np.clip(estado.x2 + 1.2 * dx_off, xmin + 0.24 * span_x, xmax - 0.24 * span_x))
        ax.text(
            x_lbl_1,
            estado.y1 + y_off_1,
            "y = x − sin x",
            color=COLOR_SEN,
            fontsize=17,
            fontweight="bold",
            va="bottom" if arriba_1 else "top",
            ha="center",
            alpha=alpha_etiq,
            clip_on=True,
            path_effects=[pe.withStroke(linewidth=3.5, foreground=FONDO_GRAFICA)],
            zorder=14,
        )
        ax.text(
            x_lbl_2,
            estado.y2 + y_off_2,
            "y = x − cos x",
            color=COLOR_COS,
            fontsize=17,
            fontweight="bold",
            va="top" if arriba_1 else "bottom",
            ha="center",
            alpha=alpha_etiq,
            clip_on=True,
            path_effects=[pe.withStroke(linewidth=3.5, foreground=FONDO_GRAFICA)],
            zorder=14,
        )

    # Leyenda fija arriba a la izquierda desde ~met 9 (aparece suave en met 8, sólida >= met 9).
    if n_met >= 8:
        alpha_ley = 0.55 if n_met == 8 else 1.0
        ax.plot([0.045, 0.105], [0.936, 0.936], transform=ax.transAxes, color=COLOR_SEN, linewidth=3.2, alpha=alpha_ley, zorder=15)
        ax.text(
            0.122,
            0.936,
            "y = x − sin x",
            transform=ax.transAxes,
            color=COLOR_SEN,
            fontsize=17.5,
            fontweight="bold",
            va="center",
            ha="left",
            alpha=alpha_ley,
            path_effects=[pe.withStroke(linewidth=3.5, foreground=FONDO_GRAFICA)],
            zorder=15,
        )
        ax.plot([0.045, 0.105], [0.892, 0.892], transform=ax.transAxes, color=COLOR_COS, linewidth=3.2, alpha=alpha_ley, zorder=15)
        ax.text(
            0.122,
            0.892,
            "y = x − cos x",
            transform=ax.transAxes,
            color=COLOR_COS,
            fontsize=17.5,
            fontweight="bold",
            va="center",
            ha="left",
            alpha=alpha_ley,
            path_effects=[pe.withStroke(linewidth=3.5, foreground=FONDO_GRAFICA)],
            zorder=15,
        )


def _dibujar_superposicion_codigo(
    fig: Figure,
    ax_ui: object,
    img_codigo: np.ndarray,
) -> None:
    """Dibuja la tarjeta fija con 4 líneas reales de simulacion.py (20–24 s).

    Parámetros:
        fig: Figura de Matplotlib donde montar el eje con la imagen de código.
        ax_ui: Eje de interfaz superior (zorder >= 25).
        img_codigo: Arreglo RGBA prerenderizado por pre_renderizar_fragmento_codigo().
    """
    tarjeta = FancyBboxPatch(
        (0.058, 0.345),
        0.884,
        0.295,
        boxstyle="round,pad=0.0,rounding_size=0.020",
        facecolor="#0A1122",
        edgecolor=BORDE_ORO,
        linewidth=2.5,
        alpha=0.95,
        zorder=26,
    )
    ax_ui.add_patch(tarjeta)

    cab = FancyBboxPatch(
        (0.058, 0.592),
        0.884,
        0.048,
        boxstyle="round,pad=0.0,rounding_size=0.016",
        facecolor="#162240",
        edgecolor=BORDE_ORO,
        linewidth=1.5,
        alpha=0.98,
        zorder=27,
    )
    ax_ui.add_patch(cab)

    ax_ui.text(
        0.086,
        0.616,
        "simulacion.py  ·  brecha_y_cruce()",
        color=ORO_BRILLANTE,
        fontsize=17,
        fontfamily="monospace",
        fontweight="bold",
        va="center",
        ha="left",
        zorder=28,
    )

    ax_cod = fig.add_axes([0.078, 0.408, 0.844, 0.165], zorder=29)
    ax_cod.imshow(img_codigo, aspect="auto", interpolation="bilinear")
    ax_cod.axis("off")

    ax_ui.plot([0.084, 0.916], [0.388, 0.388], color="#2B3958", linewidth=1.6, zorder=28)
    ax_ui.text(
        0.50,
        0.366,
        "Archivo completo en el repo (enlace en la descripción)",
        color=GRIS_TEXTO,
        fontsize=14.5,
        va="center",
        ha="center",
        zorder=28,
    )


def _dibujar_escena_simulacion(
    ax_bg: object,
    ax_ui: object,
    fig: Figure,
    t_video: float,
    estado: EstadoBarrido,
    encuentros: list[Encuentro],
    x1_ini: float,
    x2_ini: float,
    img_codigo: np.ndarray,
) -> None:
    """Dibuja las escenas 1–5 (0–36 s): gancho, referencia, cambio, núcleo y contraste.

    Parámetros:
        ax_bg: Eje de fondo para la tarjeta oscura principal.
        ax_ui: Eje de interfaz para el encabezado de escena y superposición de código.
        fig: Figura de Matplotlib donde montar el área cartesiana.
        t_video: Instante actual del vídeo en [0, 36) s.
        estado: EstadoBarrido correspondiente a t_video.
        encuentros: Lista completa de los 24 encuentros.
        x1_ini: Abscisa inicial del rastro de y = x - sin x.
        x2_ini: Abscisa inicial del rastro de y = x - cos x.
        img_codigo: Imagen RGBA del fragmento real de simulacion.py (20–24 s).
    """
    marco = FancyBboxPatch(
        (0.036, 0.155),
        0.928,
        0.741,
        boxstyle="round,pad=0.0,rounding_size=0.020",
        facecolor=FONDO_GRAFICA,
        edgecolor=BORDE_PANEL,
        linewidth=2.0,
        zorder=2,
    )
    ax_bg.add_patch(marco)

    titular, subtitulo, color_tit, tam_tit = _banner_escena(t_video, estado)
    ax_ui.text(
        0.50,
        0.867,
        titular,
        color=color_tit,
        fontsize=tam_tit,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=19,
    )
    ax_ui.text(
        0.50,
        0.834,
        subtitulo,
        color=GRIS_TEXTO,
        fontsize=14.5,
        va="center",
        ha="center",
        zorder=19,
    )

    _dibujar_trenza(
        fig,
        estado,
        encuentros,
        x1_ini,
        x2_ini,
        CAJA_EJES_SIMULACION,
        t_video,
        mostrar_separacion_inicial=(3.0 <= t_video < 5.0),
    )

    if T_CAMBIO_FIN <= t_video < T_NUCLEO_FIN:
        _dibujar_superposicion_codigo(fig, ax_ui, img_codigo)


def _dibujar_escena_veredicto(
    ax_bg: object,
    ax_ui: object,
    fig: Figure,
    t_video: float,
    estado_final: EstadoBarrido,
    encuentros: list[Encuentro],
    x1_ini: float,
    x2_ini: float,
    resumen: dict[str, object],
) -> None:
    """Dibuja la escena 6 (36–42 s): veredicto con trenza completa y una cifra por plano.

    Parámetros:
        ax_bg: Eje de fondo para el marco principal.
        ax_ui: Eje de interfaz para el veredicto y tarjeta de dato destacado.
        fig: Figura de Matplotlib donde montar la trenza final.
        t_video: Instante del vídeo en [36, 42) s.
        estado_final: Último EstadoBarrido con la trenza completa de 24 cruces.
        encuentros: Lista de los 24 encuentros medidos.
        x1_ini: Abscisa inicial del rastro de y = x - sin x.
        x2_ini: Abscisa inicial del rastro de y = x - cos x.
        resumen: Métricas medidas por simulacion.medir_resultados().
    """
    marco = FancyBboxPatch(
        (0.036, 0.155),
        0.928,
        0.741,
        boxstyle="round,pad=0.0,rounding_size=0.020",
        facecolor=FONDO_GRAFICA,
        edgecolor=BORDE_ORO,
        linewidth=2.2,
        zorder=2,
    )
    ax_bg.add_patch(marco)

    ax_ui.text(
        0.50,
        0.867,
        "Veredicto: 24 encuentros",
        color=ORO_BRILLANTE,
        fontsize=24.0,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=19,
    )
    ax_ui.text(
        0.50,
        0.834,
        "y = x − sin x  vs  y = x − cos x  ·  cada Δx = π",
        color=COLOR_BLANCO,
        fontsize=15.5,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=19,
    )

    _dibujar_trenza(
        fig,
        estado_final,
        encuentros,
        x1_ini,
        x2_ini,
        CAJA_EJES_VEREDICTO,
        t_video,
        mostrar_separacion_inicial=False,
    )

    enc_0 = encuentros[0]
    enc_22 = encuentros[22]
    enc_23 = encuentros[23]
    sep_ini = float(resumen["separacion_inicial_neg_pi_4"])  # type: ignore[arg-type]
    c_min = float(resumen["cociente_v_arco_min"])  # type: ignore[arg-type]
    c_max = float(resumen["cociente_v_arco_max"])  # type: ignore[arg-type]

    if t_video < 38.0:
        cifra = "24"
        color_cifra = COLOR_COS
        titulo_dato = "24 encuentros completos (cada Δx = π)"
        detalle = "El original mostraba 22 en 15 s · aquí van los 24 del pie"
    elif t_video < 40.0:
        cifra = formatear_decimal(sep_ini, 6)
        color_cifra = COLOR_SEN
        titulo_dato = "Separación inicial máxima √2 en x = −π/4"
        detalle = f"Velocidad por arco v₁/v₂ ∈ [{formatear_decimal(c_min, 4)}; {formatear_decimal(c_max, 4)}]"
    else:
        cifra = formatear_decimal(enc_23.x, 4)
        color_cifra = ORO_BRILLANTE
        titulo_dato = f"Último encuentro (k = 23) · k=0 en x = {formatear_decimal(enc_0.x, 4)}"
        detalle = f"Encuentro 23 (k = 22) en x = {formatear_decimal(enc_22.x, 2)} · alternan en y = x ± 1/√2"

    tarjeta_dato = FancyBboxPatch(
        (0.060, 0.178),
        0.880,
        0.246,
        boxstyle="round,pad=0.0,rounding_size=0.022",
        facecolor=FONDO_PANEL,
        edgecolor=BORDE_ORO,
        linewidth=2.4,
        zorder=18,
    )
    ax_ui.add_patch(tarjeta_dato)

    ax_ui.text(
        0.50,
        0.354,
        cifra,
        color=color_cifra,
        fontsize=48,
        fontfamily="monospace",
        fontweight="bold",
        va="center",
        ha="center",
        zorder=20,
    )
    ax_ui.text(
        0.50,
        0.274,
        titulo_dato,
        color=COLOR_BLANCO,
        fontsize=19.5,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=20,
    )
    ax_ui.text(
        0.50,
        0.220,
        detalle,
        color=GRIS_TEXTO,
        fontsize=14.5,
        va="center",
        ha="center",
        zorder=20,
    )


def _dibujar_tarjeta_final_vino(
    ax_bg: object,
    ax_ui: object,
    fig: Figure,
    logo_arr: np.ndarray,
) -> None:
    """Dibuja la escena 7 (42–45 s): tarjeta final única en fondo vino #80001E.

    Parámetros:
        ax_bg: Eje de fondo puesto a color vino completo.
        ax_ui: Eje de interfaz con marco dorado, logo v2 y textos de cierre.
        fig: Figura de Matplotlib cuyo fondo se fija en #80001E.
        logo_arr: Arreglo RGBA del logotipo assets/logo-v2.png.

    Notas:
        Diseño único sin cabecera ni pastilla, sin pie de crédito al autor
        original y sin mención de audio dentro del vídeo.
    """
    fig.patch.set_facecolor(VINO_TARJETA)
    ax_bg.set_facecolor(VINO_TARJETA)

    marco = FancyBboxPatch(
        (0.054, 0.175),
        0.892,
        0.650,
        boxstyle="round,pad=0.0,rounding_size=0.028",
        facecolor=VINO_TARJETA,
        edgecolor=BORDE_ORO,
        linewidth=3.2,
        zorder=10,
    )
    ax_ui.add_patch(marco)

    marco_logo = FancyBboxPatch(
        (0.376, 0.625),
        0.248,
        0.140,
        boxstyle="round,pad=0.0,rounding_size=0.024",
        facecolor="#190814",
        edgecolor=BORDE_ORO,
        linewidth=2.4,
        zorder=14,
    )
    ax_ui.add_patch(marco_logo)

    oi_logo = OffsetImage(logo_arr, zoom=1.40)
    ab_logo = AnnotationBbox(
        oi_logo,
        (0.50, 0.695),
        frameon=False,
        xycoords=ax_ui.transAxes,
        zorder=15,
    )
    ax_ui.add_artist(ab_logo)

    ax_ui.text(
        0.50,
        0.535,
        "¡Suscríbete!",
        color=ORO_BRILLANTE,
        fontsize=46,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=15,
    )
    ax_ui.text(
        0.50,
        0.422,
        "Ciencia y tecnología",
        color=COLOR_BLANCO,
        fontsize=36,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=15,
    )
    ax_ui.text(
        0.50,
        0.368,
        "sin humo",
        color=COLOR_BLANCO,
        fontsize=38,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=15,
    )
    ax_ui.text(
        0.50,
        0.258,
        "@reoxlab",
        color=ORO_BRILLANTE,
        fontsize=34,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=15,
    )


def dibujar_fotograma(
    fig: Figure,
    cuadro: int,
    estados: list[EstadoBarrido],
    encuentros: list[Encuentro],
    x1_ini: float,
    x2_ini: float,
    resumen: dict[str, object],
    img_codigo: np.ndarray,
    logo_arr: np.ndarray,
    logo_grande: np.ndarray,
) -> None:
    """Dibuja un fotograma completo sobre `fig` según el índice temporal.

    Parámetros:
        fig: Figura Matplotlib de 1080x1920 px.
        cuadro: Índice entero del fotograma en [0, TOTAL_FOTOGRAMAS).
        estados: Trayectoria precalculada del barrido de 36,0 s.
        encuentros: Lista ordenada de los 24 encuentros entre las curvas.
        x1_ini: Abscisa inicial del rastro de y = x - sin x.
        x2_ini: Abscisa inicial del rastro de y = x - cos x.
        resumen: Métricas verificadas por simulacion.medir_resultados().
        img_codigo: Imagen RGBA prerenderizada de 4 líneas reales de simulacion.py.
        logo_arr: Arreglo RGBA del logotipo v2 para la cabecera.
        logo_grande: Arreglo RGBA del logotipo v2 para la tarjeta final vino.
    """
    t_video = cuadro / float(FPS)

    fig.clf()
    fig.patch.set_facecolor(FONDO_GENERAL)

    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=1)
    ax_bg.set_facecolor(FONDO_GENERAL)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")

    ax_ui = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=25)
    ax_ui.patch.set_alpha(0.0)
    ax_ui.set_xlim(0.0, 1.0)
    ax_ui.set_ylim(0.0, 1.0)
    ax_ui.axis("off")

    if t_video >= T_VEREDICTO_FIN:
        _dibujar_tarjeta_final_vino(ax_bg, ax_ui, fig, logo_grande)
        return

    if cuadro < len(estados):
        _dibujar_escena_simulacion(
            ax_bg,
            ax_ui,
            fig,
            t_video,
            estados[cuadro],
            encuentros,
            x1_ini,
            x2_ini,
            img_codigo,
        )
    else:
        _dibujar_escena_veredicto(
            ax_bg,
            ax_ui,
            fig,
            t_video,
            estados[-1],
            encuentros,
            x1_ini,
            x2_ini,
            resumen,
        )

    _dibujar_cabecera_y_pastilla(ax_ui, logo_arr)


def renderizar_video(ruta_salida: Path = RUTA_VIDEO) -> Path:
    """Genera el vídeo MP4 completo de 45,0 s (1080x1920, 30 fps) con audio CC0.

    Parámetros:
        ruta_salida: Ruta destino del archivo MP4 final.

    Devuelve:
        Ruta al archivo MP4 creado tras verificar el cierre limpio de FFmpeg.
    """
    estados = trayectoria_barrido(fps=FPS)
    encuentros = calcular_encuentros(n=NUM_ENCUENTROS, fps=FPS)
    x1_ini, x2_ini = inicio_trazo_centrado()
    resumen = medir_resultados(fps=FPS)
    img_codigo = pre_renderizar_fragmento_codigo()
    logo_arr = cargar_logo(120)
    logo_grande = cargar_logo(128)

    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    parcial = ruta_salida.with_suffix(".part.mp4")

    with TemporaryDirectory() as tmpdir:
        ruta_wav = Path(tmpdir) / "musica_cc0.wav"
        generar_musica_cc0(ruta_wav, duracion_s=DURACION_VIDEO_S, encuentros=encuentros)

        cmd_ffmpeg = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "-s",
            f"{ANCHO}x{ALTO}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(ruta_wav),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            f"{DURACION_VIDEO_S:.3f}",
            "-movflags",
            "+faststart",
            "-metadata",
            "comment=Musica propia sintetizada en Python · CC0 1.0 · Reox Lab",
            str(parcial),
        ]

        proc = subprocess.Popen(cmd_ffmpeg, stdin=subprocess.PIPE)
        assert proc.stdin is not None

        fig = Figure(figsize=(ANCHO / 100.0, ALTO / 100.0), dpi=100, facecolor=FONDO_GENERAL)
        canvas = FigureCanvasAgg(fig)

        try:
            for cuadro in range(TOTAL_FOTOGRAMAS):
                dibujar_fotograma(
                    fig,
                    cuadro,
                    estados,
                    encuentros,
                    x1_ini,
                    x2_ini,
                    resumen,
                    img_codigo,
                    logo_arr,
                    logo_grande,
                )
                canvas.draw()
                proc.stdin.write(canvas.buffer_rgba())

            proc.stdin.close()
        finally:
            rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg terminó con código de error {rc}")

    parcial.replace(ruta_salida)
    return ruta_salida


if __name__ == "__main__":
    salida = renderizar_video()
    print(f"Vídeo generado correctamente en: {salida}")
