"""Renderizador del vídeo vertical 9:16 (45,0 s, 1080x1920, 30 fps) para Reox Lab.

Elige Matplotlib (backend Agg) combinado con Pillow (resaltado Pygments del
código real y recorte del logotipo v2) y FFmpeg (codificación H.264/AAC),
canalizando los cuadros RGBA crudos directamente sin archivos intermedios.

Fases del vídeo:
    0,0–12,0 s: desplazamiento completo por todo el archivo simulacion.py.
   12,0–40,0 s: trenza y = x - sin x e y = x - cos x hasta «met 24» (x ≈ 73,04).
   40,0–42,0 s: trenza completa fija con «met 24» y la fórmula de la brecha.
   42,0–45,0 s: tarjeta de resultados medidos y tarjeta de suscripción @reoxlab.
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
    DURACION_BARRIDO_S,
    DURACION_BRECHA_S,
    DURACION_CODIGO_S,
    DURACION_VIDEO_S,
    FPS_SIMULACION,
    NUM_ENCUENTROS,
    Encuentro,
    EstadoBarrido,
    calcular_encuentros,
    curva_cos,
    curva_sen,
    medir_resultados,
    trayectoria_barrido,
)


BASE = Path(__file__).resolve().parent
RUTA_LOGO = BASE / "assets/logo-v2.png"
RUTA_VIDEO = BASE / "video/curvas-sen-cos-9x16-v100.mp4"
RUTA_CODIGO = BASE / "simulacion.py"
FUENTE_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

ANCHO = 1080
ALTO = 1920
FPS = FPS_SIMULACION
TOTAL_FOTOGRAMAS = int(round(DURACION_VIDEO_S * FPS))

# Paleta documentada: fondo #0B0B0B en la gráfica (fiel al original), curvas
# verde menta (#7AC3B0) y coral (#E87A5C), más identidad Reox Lab en oro/azul.
FONDO_GENERAL = "#050609"
FONDO_GRAFICA = "#0B0B0B"
FONDO_PANEL = "#0B1120"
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


def formatear_decimal(valor: float, decimales: int = 4) -> str:
    """Formatea un número real usando coma decimal española.

    Parámetros:
        valor: Número real a representar.
        decimales: Cantidad de cifras decimales tras la coma.

    Devuelve:
        Cadena con coma decimal (por ejemplo: '73,0420').
    """
    return f"{valor:.{decimales}f}".replace(".", ",")


@lru_cache(maxsize=1)
def cargar_logo(tamano: int = 148) -> np.ndarray:
    """Carga assets/logo-v2.png y aplica una máscara de esquinas redondeadas.

    Parámetros:
        tamano: Tamaño cuadrado en píxeles de la imagen normalizada.

    Devuelve:
        Arreglo RGBA uint8 (tamano, tamano, 4) listo para OffsetImage.
    """
    img = (
        Image.open(RUTA_LOGO)
        .convert("RGBA")
        .resize((tamano, tamano), Image.Resampling.LANCZOS)
    )
    mascara = Image.new("L", img.size, 0)
    dib = ImageDraw.Draw(mascara)
    radio = max(12, int(round(tamano * 0.16)))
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
        return "#7E90AC"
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
    return "#E6ECF7"


@lru_cache(maxsize=1)
def pre_renderizar_codigo(ancho_px: int = 980) -> tuple[np.ndarray, int]:
    """Rasteriza todo el archivo simulacion.py con resaltado de sintaxis.

    Ajusta las líneas muy largas con salto visual para que ninguna instrucción
    quede recortada por el margen derecho durante el desplazamiento de 0 a 12 s.

    Parámetros:
        ancho_px: Anchura del lienzo de código en píxeles.

    Devuelve:
        Tupla (imagen_rgb_uint8, total_lineas_reales) de simulacion.py.
    """
    codigo = RUTA_CODIGO.read_text(encoding="utf-8")
    lineas_reales = codigo.splitlines()
    fuente = ImageFont.truetype(FUENTE_MONO, 14)
    alto_linea = 22
    margen_sup = 24
    x_codigo = 56
    max_x = ancho_px - 18

    # Tokeniza cada línea real y reparte en renglones visuales si supera max_x.
    filas_visuales: list[tuple[int | None, list[tuple[str, str]]]] = []
    lexer = PythonLexer()
    lienzo_medida = Image.new("RGB", (10, 10))
    dib_medida = ImageDraw.Draw(lienzo_medida)

    for idx, linea in enumerate(lineas_reales):
        tokens_linea: list[tuple[str, str]] = []
        for tipo, texto in lex(linea, lexer):
            limpio = texto.replace("\n", "")
            if limpio:
                tokens_linea.append((limpio, _color_token(tipo)))

        renglon_actual: list[tuple[str, str]] = []
        x_cursor = x_codigo
        primer_renglon = True

        if not tokens_linea:
            filas_visuales.append((idx + 1, []))
            continue

        for texto_tok, color_tok in tokens_linea:
            # Divide tokens largos carácter a carácter solo si exceden el ancho útil.
            ancho_tok = dib_medida.textlength(texto_tok, font=fuente)
            if x_cursor + ancho_tok <= max_x:
                renglon_actual.append((texto_tok, color_tok))
                x_cursor += ancho_tok
            else:
                if renglon_actual:
                    filas_visuales.append((idx + 1 if primer_renglon else None, renglon_actual))
                    primer_renglon = False
                    renglon_actual = []
                    x_cursor = x_codigo + 28
                for ch in texto_tok:
                    w_ch = dib_medida.textlength(ch, font=fuente)
                    if x_cursor + w_ch > max_x and renglon_actual:
                        filas_visuales.append((idx + 1 if primer_renglon else None, renglon_actual))
                        primer_renglon = False
                        renglon_actual = []
                        x_cursor = x_codigo + 28
                    renglon_actual.append((ch, color_tok))
                    x_cursor += w_ch

        if renglon_actual:
            filas_visuales.append((idx + 1 if primer_renglon else None, renglon_actual))

    alto_tot = margen_sup * 2 + len(filas_visuales) * alto_linea
    lienzo = Image.new("RGB", (ancho_px, alto_tot), (11, 17, 32))
    dib = ImageDraw.Draw(lienzo)

    for r_idx, (num_linea, segmentos) in enumerate(filas_visuales):
        y = margen_sup + r_idx * alto_linea
        if num_linea is not None:
            dib.text((10, y), f"{num_linea:3d}", fill="#546687", font=fuente)
            x = x_codigo
        else:
            dib.text((x_codigo + 6, y), "↳", fill="#475569", font=fuente)
            x = x_codigo + 28
        for txt, col in segmentos:
            dib.text((x, y), txt, fill=col, font=fuente)
            x += dib.textlength(txt, font=fuente)

    return np.asarray(lienzo), len(lineas_reales)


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


def _dibujar_cabecera_y_pie(ax_ui: object, logo_arr: np.ndarray) -> None:
    """Dibuja la pastilla superior fija con el logo v2, el título y el pie fijo.

    Parámetros:
        ax_ui: Eje transparente en coordenadas normalizadas [0, 1].
        logo_arr: Arreglo RGBA del logotipo assets/logo-v2.png.
    """
    pastilla = FancyBboxPatch(
        (0.036, 0.878),
        0.928,
        0.095,
        boxstyle="round,pad=0.0,rounding_size=0.022",
        facecolor="#0A101E",
        edgecolor=BORDE_ORO,
        linewidth=2.4,
        zorder=20,
    )
    ax_ui.add_patch(pastilla)

    oi = OffsetImage(logo_arr, zoom=0.78)
    ab = AnnotationBbox(
        oi,
        (0.104, 0.926),
        frameon=False,
        xycoords=ax_ui.transAxes,
        zorder=25,
    )
    ax_ui.add_artist(ab)

    ax_ui.text(
        0.562,
        0.945,
        "Dos curvas que se",
        color=CREMA_TITULO,
        fontsize=24,
        fontfamily="serif",
        fontweight="bold",
        va="center",
        ha="center",
        zorder=25,
    )
    ax_ui.text(
        0.562,
        0.903,
        "encuentran 24 veces",
        color="#DFC482",
        fontsize=24,
        fontfamily="serif",
        fontweight="bold",
        va="center",
        ha="center",
        zorder=25,
    )

    # Pie fijo obligatorio en todos los fotogramas del vídeo.
    ax_ui.text(
        0.50,
        0.026,
        "Simulado con Python",
        color=GRIS_TEXTO,
        fontsize=20,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=25,
    )


def _dibujar_segmento_codigo(
    ax_bg: object,
    ax_ui: object,
    fig: Figure,
    t_video: float,
    img_codigo: np.ndarray,
    total_lineas: int,
) -> None:
    """Dibuja el panel de código desplazándose por todo simulacion.py (0-12 s).

    Parámetros:
        ax_bg: Eje de fondo opaco.
        ax_ui: Eje de interfaz superior.
        fig: Figura de Matplotlib donde añadir el visor del código.
        t_video: Instante actual del vídeo en [0,0, 12,0) s.
        img_codigo: Tira RGB prerenderizada de simulacion.py.
        total_lineas: Número total de líneas reales del archivo fuente.
    """
    tarjeta = FancyBboxPatch(
        (0.036, 0.058),
        0.928,
        0.802,
        boxstyle="round,pad=0.0,rounding_size=0.020",
        facecolor=FONDO_PANEL,
        edgecolor=BORDE_PANEL,
        linewidth=2.0,
        zorder=2,
    )
    ax_bg.add_patch(tarjeta)

    cab = FancyBboxPatch(
        (0.036, 0.810),
        0.928,
        0.050,
        boxstyle="round,pad=0.0,rounding_size=0.015",
        facecolor="#131D36",
        edgecolor=BORDE_PANEL,
        linewidth=1.5,
        zorder=7,
    )
    ax_ui.add_patch(cab)

    progreso = float(np.clip((t_video - 0.35) / 11.25, 0.0, 1.0))
    ax_ui.text(
        0.062,
        0.835,
        f"simulacion.py · Código Python real ({total_lineas} líneas)",
        color=ORO_BRILLANTE,
        fontsize=15.5,
        fontweight="bold",
        va="center",
        ha="left",
        zorder=10,
    )
    ax_ui.text(
        0.940,
        0.835,
        f"{int(round(progreso * 100)):3d} %",
        color=GRIS_TEXTO,
        fontsize=14,
        fontweight="bold",
        va="center",
        ha="right",
        zorder=10,
    )

    ax_cod = fig.add_axes([0.048, 0.070, 0.904, 0.732], zorder=5)
    ax_cod.set_facecolor(FONDO_PANEL)
    ax_cod.axis("off")

    alto_img, ancho_img, _ = img_codigo.shape
    alto_ventana = int(round(0.732 * ALTO * 0.94))
    y_max_scroll = max(0, alto_img - alto_ventana)
    y0 = int(round(progreso * y_max_scroll))
    recorte = img_codigo[y0 : y0 + alto_ventana, :ancho_img]
    ax_cod.imshow(recorte, aspect="auto", interpolation="bilinear")


def _dibujar_trenza(
    ax_bg: object,
    fig: Figure,
    estado: EstadoBarrido,
    encuentros: list[Encuentro],
    x1_ini: float,
    x2_ini: float,
    mostrar_formula_brecha: bool = False,
) -> None:
    """Dibuja la gráfica cartesiana de la trenza y = x - sin x e y = x - cos x.

    No traza las rectas auxiliares y = x ni y = x ± 1/√2 (fiel al original y a
    la especificación). Muestra puntos blancos permanentes y anillos grises
    expansivos en cada encuentro, contador «met N» en coral arriba a la derecha
    y etiquetas que pasan de seguir las cabezas a leyenda fija arriba a la izquierda.

    Parámetros:
        ax_bg: Eje de fondo opaco.
        fig: Figura de Matplotlib donde montar el área cartesiana.
        estado: EstadoBarrido del cuadro actual (posiciones, cámara y met N).
        encuentros: Lista completa de los 24 encuentros con sus tiempos y coords.
        x1_ini: Abscisa inicial de la curva y = x - sin x en el barrido.
        x2_ini: Abscisa inicial de la curva y = x - cos x en el barrido.
        mostrar_formula_brecha: Si es True, superpone la fórmula de la brecha (40-42 s).
    """
    marco = FancyBboxPatch(
        (0.030, 0.054),
        0.940,
        0.812,
        boxstyle="round,pad=0.0,rounding_size=0.018",
        facecolor=FONDO_GRAFICA,
        edgecolor="#222730",
        linewidth=1.5,
        zorder=2,
    )
    ax_bg.add_patch(marco)

    ax = fig.add_axes([0.040, 0.060, 0.920, 0.800], zorder=4)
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
                linewidth=1.3 if es_eje else 0.7,
                alpha=0.85 if es_eje else 0.75,
                zorder=1,
            )
    for yv in y_ticks:
        if ymin <= yv <= ymax:
            es_eje = abs(yv) < 1e-6
            ax.axhline(
                yv,
                color=EJE_GRIS if es_eje else REJILLA_GRIS,
                linewidth=1.3 if es_eje else 0.7,
                alpha=0.85 if es_eje else 0.75,
                zorder=1,
            )

    ax.set_xticks([])
    ax.set_yticks([])
    for lado in ax.spines.values():
        lado.set_visible(False)

    # Rastro permanente de ambas curvas hasta la posición actual de cada cabeza.
    xs_d, y_sen_d, y_cos_d, _ = _curvas_densas()
    m1 = (xs_d >= x1_ini) & (xs_d <= estado.x1)
    xs_t1 = np.concatenate([[x1_ini], xs_d[m1], [estado.x1]])
    ys_t1 = np.concatenate([[float(curva_sen(x1_ini))], y_sen_d[m1], [estado.y1]])

    m2 = (xs_d >= x2_ini) & (xs_d <= estado.x2)
    xs_t2 = np.concatenate([[x2_ini], xs_d[m2], [estado.x2]])
    ys_t2 = np.concatenate([[float(curva_cos(x2_ini))], y_cos_d[m2], [estado.y2]])

    ax.plot(xs_t1, ys_t1, color=COLOR_SEN, linewidth=2.6, solid_capstyle="round", zorder=4)
    ax.plot(xs_t2, ys_t2, color=COLOR_COS, linewidth=2.6, solid_capstyle="round", zorder=4)

    # Puntos blancos permanentes en ventana + anillos grises expansivos en cada cruce.
    tam_punto_cruce = float(np.clip(7.5 - 0.032 * span_x, 4.8, 7.5))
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
                radio_a = span_x * (0.012 + 0.055 * (prog_a**0.75))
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

    # Cabezas sólidas activas con ligero halo de contraste.
    ax.plot(estado.x1, estado.y1, marker="o", markersize=11.0, color=COLOR_SEN, alpha=0.28, zorder=9)
    ax.plot(estado.x1, estado.y1, marker="o", markersize=7.2, color=COLOR_SEN, zorder=10)
    ax.plot(estado.x2, estado.y2, marker="o", markersize=11.0, color=COLOR_COS, alpha=0.28, zorder=9)
    ax.plot(estado.x2, estado.y2, marker="o", markersize=7.2, color=COLOR_COS, zorder=10)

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

    # Etiquetas pegadas a las cabezas al principio (~hasta met 8, desvanecen hacia met 9).
    n_met = estado.encuentros_visibles
    if n_met <= 8:
        alpha_etiq = 1.0
    elif n_met == 9:
        t8 = encuentros[7].tiempo_barrido_s
        t9 = encuentros[8].tiempo_barrido_s
        alpha_etiq = max(0.0, 1.0 - (estado.t_barrido_s - t8) / max(t9 - t8, 0.2))
    else:
        alpha_etiq = 0.0

    if alpha_etiq > 0.02:
        dy_off = 0.032 * (ymax - ymin)
        dx_off = 0.045 * span_x
        # Mantiene las etiquetas legibles sin solaparse con las curvas ni salirse del cuadro.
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

    # Leyenda fija arriba a la izquierda a partir del encuentro 12-13.
    if n_met >= 12:
        alpha_ley = 0.55 if n_met == 12 else 1.0
        ax.plot([0.045, 0.105], [0.938, 0.938], transform=ax.transAxes, color=COLOR_SEN, linewidth=3.2, alpha=alpha_ley, zorder=15)
        ax.text(
            0.122,
            0.938,
            "y = x − sin x",
            transform=ax.transAxes,
            color=COLOR_SEN,
            fontsize=18,
            fontweight="bold",
            va="center",
            ha="left",
            alpha=alpha_ley,
            path_effects=[pe.withStroke(linewidth=3.5, foreground=FONDO_GRAFICA)],
            zorder=15,
        )
        ax.plot([0.045, 0.105], [0.902, 0.902], transform=ax.transAxes, color=COLOR_COS, linewidth=3.2, alpha=alpha_ley, zorder=15)
        ax.text(
            0.122,
            0.902,
            "y = x − cos x",
            transform=ax.transAxes,
            color=COLOR_COS,
            fontsize=18,
            fontweight="bold",
            va="center",
            ha="left",
            alpha=alpha_ley,
            path_effects=[pe.withStroke(linewidth=3.5, foreground=FONDO_GRAFICA)],
            zorder=15,
        )

    if mostrar_formula_brecha:
        caja = FancyBboxPatch(
            (0.06, 0.04),
            0.88,
            0.145,
            transform=ax.transAxes,
            boxstyle="round,pad=0.0,rounding_size=0.025",
            facecolor="#0B1120",
            edgecolor=BORDE_ORO,
            linewidth=2.2,
            alpha=0.94,
            zorder=16,
        )
        ax.add_patch(caja)
        ax.text(
            0.50,
            0.132,
            "sin x − cos x = √2·sin(x − π/4)",
            transform=ax.transAxes,
            color=ORO_BRILLANTE,
            fontsize=24,
            fontweight="bold",
            va="center",
            ha="center",
            zorder=17,
        )
        ax.text(
            0.50,
            0.078,
            "24 encuentros en x_k = π/4 + kπ  (y_k = x_k ± 1/√2)",
            transform=ax.transAxes,
            color=GRIS_TEXTO,
            fontsize=15.5,
            fontweight="bold",
            va="center",
            ha="center",
            zorder=17,
        )


def _dibujar_tarjeta_final(
    ax_ui: object,
    logo_arr: np.ndarray,
    resumen: dict[str, object],
) -> None:
    """Dibuja la tarjeta de resultados medidos y la tarjeta de suscripción (42-45 s).

    Parámetros:
        ax_ui: Eje de interfaz en coordenadas normalizadas [0, 1].
        logo_arr: Arreglo RGBA del logotipo v2 de Reox Lab.
        resumen: Diccionario de métricas devuelto por simulacion.medir_resultados().
    """
    encuentros: list[Encuentro] = resumen["encuentros"]  # type: ignore[assignment]
    enc_0 = encuentros[0]
    enc_22 = encuentros[22]
    enc_23 = encuentros[23]
    sep_ini = float(resumen["separacion_inicial_neg_pi_4"])  # type: ignore[arg-type]
    c_min = float(resumen["cociente_v_arco_min"])  # type: ignore[arg-type]
    c_max = float(resumen["cociente_v_arco_max"])  # type: ignore[arg-type]

    card_res = FancyBboxPatch(
        (0.036, 0.332),
        0.928,
        0.520,
        boxstyle="round,pad=0.0,rounding_size=0.022",
        facecolor=FONDO_PANEL,
        edgecolor=BORDE_ORO,
        linewidth=2.2,
        zorder=6,
    )
    ax_ui.add_patch(card_res)

    ax_ui.text(
        0.50,
        0.818,
        "Resultados medidos en Python",
        color=ORO_BRILLANTE,
        fontsize=24,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=9,
    )
    ax_ui.text(
        0.50,
        0.782,
        "y = x − sin x   vs   y = x − cos x",
        color=CREMA_TITULO,
        fontsize=17,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=9,
    )

    items = [
        (
            "SEPARACIÓN INICIAL (x = −π/4)",
            f"√2 = {formatear_decimal(sep_ini, 6)}  (máxima posible)",
            COLOR_SEN,
        ),
        (
            "ENCUENTROS COMPLETOS (k = 0…23)",
            f"{len(encuentros)} cruces («met 24»), cada Δx = π",
            COLOR_COS,
        ),
        (
            "PRIMER Y ÚLTIMO ENCUENTRO",
            f"k=0: x = {formatear_decimal(enc_0.x, 4)}  ·  k=23: x = {formatear_decimal(enc_23.x, 4)}",
            COLOR_BLANCO,
        ),
        (
            "ENCUENTRO 23 Y 24 (PIE vs VÍDEO)",
            f"k=22: x = {formatear_decimal(enc_22.x, 2)} (orig. 15 s)  ·  k=23: x = {formatear_decimal(enc_23.x, 2)} (aquí)",
            GRIS_TEXTO,
        ),
        (
            "VELOCIDAD POR LONGITUD DE ARCO",
            f"Cociente v₁ / v₂ ∈ [{formatear_decimal(c_min, 4)}; {formatear_decimal(c_max, 4)}]",
            COLOR_SEN,
        ),
    ]

    y_it = 0.692
    for etiqueta, texto, col in items:
        caja = FancyBboxPatch(
            (0.064, y_it),
            0.872,
            0.068,
            boxstyle="round,pad=0.0,rounding_size=0.012",
            facecolor="#0E172B",
            edgecolor=BORDE_PANEL,
            linewidth=1.2,
            zorder=8,
        )
        ax_ui.add_patch(caja)
        ax_ui.text(
            0.084,
            y_it + 0.047,
            etiqueta,
            color="#94A3B8",
            fontsize=12.5,
            fontweight="bold",
            va="center",
            ha="left",
            zorder=9,
        )
        ax_ui.text(
            0.084,
            y_it + 0.019,
            texto,
            color=col,
            fontsize=15.5,
            fontweight="bold",
            va="center",
            ha="left",
            zorder=9,
        )
        y_it -= 0.084

    # Tarjeta de suscripción exclusiva de los últimos 3 segundos (42-45 s).
    card_sub = FancyBboxPatch(
        (0.036, 0.064),
        0.928,
        0.244,
        boxstyle="round,pad=0.0,rounding_size=0.024",
        facecolor="#111A33",
        edgecolor=ORO_BRILLANTE,
        linewidth=2.8,
        zorder=6,
    )
    ax_ui.add_patch(card_sub)

    oi_sub = OffsetImage(logo_arr, zoom=1.15)
    ab_sub = AnnotationBbox(
        oi_sub,
        (0.162, 0.186),
        frameon=False,
        xycoords=ax_ui.transAxes,
        zorder=10,
    )
    ax_ui.add_artist(ab_sub)

    ax_ui.text(
        0.295,
        0.238,
        "@reoxlab",
        color=ORO_BRILLANTE,
        fontsize=34,
        fontweight="bold",
        va="center",
        ha="left",
        zorder=10,
    )
    ax_ui.text(
        0.295,
        0.171,
        "Ciencia y tecnología sin humo",
        color=COLOR_BLANCO,
        fontsize=24,
        fontweight="bold",
        va="center",
        ha="left",
        zorder=10,
    )
    ax_ui.text(
        0.295,
        0.110,
        "Inspirado en matharium · Audio propio CC0 1.0",
        color=GRIS_TEXTO,
        fontsize=15.5,
        va="center",
        ha="left",
        zorder=10,
    )


def dibujar_fotograma(
    fig: Figure,
    cuadro: int,
    estados: list[EstadoBarrido],
    encuentros: list[Encuentro],
    resumen: dict[str, object],
    img_codigo: np.ndarray,
    total_lineas: int,
    logo_arr: np.ndarray,
) -> None:
    """Dibuja un fotograma completo sobre `fig` según el índice temporal.

    Parámetros:
        fig: Figura Matplotlib de 1080x1920 px.
        cuadro: Índice entero del fotograma en [0, TOTAL_FOTOGRAMAS).
        estados: Trayectoria precalculada del barrido de 28,0 s.
        encuentros: Lista ordenada de los 24 encuentros entre las curvas.
        resumen: Métricas verificadas por simulacion.medir_resultados().
        img_codigo: Tira RGB prerenderizada de simulacion.py.
        total_lineas: Número total de líneas reales de simulacion.py.
        logo_arr: Arreglo RGBA del logotipo v2 de Reox Lab.
    """
    t_video = cuadro / float(FPS)
    n_codigo = int(round(DURACION_CODIGO_S * FPS))
    n_barrido = int(round(DURACION_BARRIDO_S * FPS))
    n_brecha = int(round(DURACION_BRECHA_S * FPS))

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

    x1_ini = estados[0].x1
    x2_ini = estados[0].x2

    if cuadro < n_codigo:
        _dibujar_segmento_codigo(ax_bg, ax_ui, fig, t_video, img_codigo, total_lineas)
    elif cuadro < n_codigo + n_barrido:
        _dibujar_trenza(
            ax_bg,
            fig,
            estados[cuadro - n_codigo],
            encuentros,
            x1_ini,
            x2_ini,
            mostrar_formula_brecha=False,
        )
    elif cuadro < n_codigo + n_barrido + n_brecha:
        _dibujar_trenza(
            ax_bg,
            fig,
            estados[-1],
            encuentros,
            x1_ini,
            x2_ini,
            mostrar_formula_brecha=True,
        )
    else:
        _dibujar_tarjeta_final(ax_ui, logo_arr, resumen)

    _dibujar_cabecera_y_pie(ax_ui, logo_arr)


def renderizar_video(ruta_salida: Path = RUTA_VIDEO) -> Path:
    """Genera el vídeo MP4 completo de 45,0 s (1080x1920, 30 fps) con audio CC0.

    Parámetros:
        ruta_salida: Ruta destino del archivo MP4 final.

    Devuelve:
        Ruta al archivo MP4 creado tras verificar el cierre limpio de FFmpeg.
    """
    estados = trayectoria_barrido(fps=FPS)
    encuentros = calcular_encuentros(n=NUM_ENCUENTROS, fps=FPS)
    resumen = medir_resultados(fps=FPS)
    img_codigo, total_lineas = pre_renderizar_codigo()
    logo_arr = cargar_logo(148)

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
                    resumen,
                    img_codigo,
                    total_lineas,
                    logo_arr,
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
