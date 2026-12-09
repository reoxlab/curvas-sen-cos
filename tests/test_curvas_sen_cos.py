"""Pruebas matemáticas, de longitud de arco, documentales y audiovisuales v1.1.0."""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from render import CAJA_EJES_SIMULACION
from simulacion import (
    DURACION_BARRIDO_S,
    DURACION_VIDEO_S,
    FPS_SIMULACION,
    INV_RAIZ2,
    NUM_ENCUENTROS,
    RAIZ2,
    X_SEPARACION_MAX,
    brecha_curvas,
    brecha_y_cruce,
    calcular_encuentros,
    curva_cos,
    curva_sen,
    medir_resultados,
    separacion_vertical,
    trayectoria_barrido,
    verificar_monotonia_y_acotacion,
)


BASE = Path(__file__).resolve().parents[1]
RUTA_VIDEO = BASE / "video/curvas-sen-cos-9x16-v110.mp4"
RUTA_LOGO = BASE / "assets/logo-v2.png"
FUENTE_SANS = "/usr/share/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf"
FUENTE_NEGRITA = "/usr/share/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"
FUENTE_MONO_NEGRITA = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def _extraer_fotograma_rgb(ruta_video: Path, instante_s: float) -> np.ndarray:
    """Extrae un fotograma RGB exacto del MP4 decodificado con FFmpeg.

    Parámetros:
        ruta_video: Ruta al archivo MP4 final.
        instante_s: Instante temporal en segundos donde decodificar el cuadro.

    Devuelve:
        Arreglo uint8 (1920, 1080, 3) del fotograma decodificado.
    """
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{instante_s:.3f}",
        "-i",
        str(ruta_video),
        "-frames:v",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    crudo = subprocess.check_output(cmd)
    return np.frombuffer(crudo, dtype=np.uint8).reshape((1920, 1080, 3))


def _correlacion_normalizada_max(
    region: np.ndarray, plantilla: np.ndarray
) -> float:
    """Calcula la correlación cruzada normalizada máxima en 2D mediante FFT.

    Parámetros:
        region: Subimagen 2D en escala de grises donde buscar.
        plantilla: Plantilla 2D más pequeña que se desea localizar.

    Devuelve:
        Coeficiente de correlación de Pearson máximo en [-1,0, 1,0].
    """
    img = region.astype(np.float64)
    tpl = plantilla.astype(np.float64)
    tpl_zm = tpl - np.mean(tpl)
    tpl_norm = np.sqrt(np.sum(tpl_zm**2))
    if tpl_norm < 1e-9:
        return 0.0

    th, tw = tpl.shape
    ih, iw = img.shape
    fh = int(2 ** np.ceil(np.log2(ih + th)))
    fw = int(2 ** np.ceil(np.log2(iw + tw)))

    num = np.fft.irfft2(
        np.fft.rfft2(img, (fh, fw)) * np.conj(np.fft.rfft2(tpl_zm, (fh, fw))),
        (fh, fw),
    )[: ih - th + 1, : iw - tw + 1]

    cs1 = np.pad(img, ((1, 0), (1, 0))).cumsum(axis=0).cumsum(axis=1)
    cs2 = np.pad(img**2, ((1, 0), (1, 0))).cumsum(axis=0).cumsum(axis=1)
    s1 = cs1[th:, tw:] - cs1[:-th, tw:] - cs1[th:, :-tw] + cs1[:-th, :-tw]
    s2 = cs2[th:, tw:] - cs2[:-th, tw:] - cs2[th:, :-tw] + cs2[:-th, :-tw]
    var_local = np.maximum(s2 - (s1**2) / (th * tw), 1e-6)
    return float(np.max(num / (tpl_norm * np.sqrt(var_local))))


def _plantilla_texto(
    texto: str, tamano_px: int, negrita: bool = False, mono: bool = False
) -> np.ndarray:
    """Rasteriza una cadena de texto como plantilla de luminancia para buscarla en cuadros.

    Parámetros:
        texto: Cadena exacta a buscar.
        tamano_px: Altura nominal de la tipografía en píxeles.
        negrita: Usa DejaVuSans-Bold cuando es True.
        mono: Usa DejaVuSansMono-Bold cuando es True.

    Devuelve:
        Arreglo 2D float64 recortado al rectángulo mínimo no nulo del texto.
    """
    if mono:
        ruta_f = FUENTE_MONO_NEGRITA
    elif negrita:
        ruta_f = FUENTE_NEGRITA
    else:
        ruta_f = FUENTE_SANS
    fuente = ImageFont.truetype(ruta_f, tamano_px)
    lienzo = Image.new("L", (1040, 220), 0)
    dib = ImageDraw.Draw(lienzo)
    dib.text((16, 16), texto, fill=255, font=fuente)
    caja = lienzo.getbbox()
    assert caja is not None
    return np.asarray(lienzo.crop(caja), dtype=np.float64)


def _max_ncc_multiescala(
    region: np.ndarray,
    texto: str,
    tamanos: tuple[int, ...],
    negrita: bool = False,
    mono: bool = False,
) -> float:
    """Evalúa la máxima correlación normalizada de un texto en varias escalas.

    Parámetros:
        region: Subimagen 2D de luminancia.
        texto: Cadena objetivo a detectar.
        tamanos: Tupla de tamaños en píxeles a probar.
        negrita: Indica si el texto usa variante en negrita.
        mono: Indica si el texto usa tipografía monoespaciada.

    Devuelve:
        Mayor coeficiente de correlación hallado entre las escalas probadas.
    """
    mejor = -1.0
    for tam in tamanos:
        tpl = _plantilla_texto(texto, tam, negrita=negrita, mono=mono)
        if tpl.shape[0] < region.shape[0] and tpl.shape[1] < region.shape[1]:
            mejor = max(mejor, _correlacion_normalizada_max(region, tpl))
    return mejor


def test_1_hay_24_encuentros_en_pi_cuartos_mas_k_pi() -> None:
    """Test 1: exactamente 24 encuentros en x_k = π/4 + kπ (k = 0..23), tol ±0,01."""
    encuentros = calcular_encuentros()
    assert len(encuentros) == 24
    for k, enc in enumerate(encuentros):
        esperado = math.pi / 4.0 + k * math.pi
        assert enc.indice_k == k
        assert enc.numero == k + 1
        assert math.isclose(enc.x, esperado, abs_tol=0.01)
        assert math.isclose(float(brecha_curvas(enc.x)), 0.0, abs_tol=1e-12)
        b_aux, xk_aux = brecha_y_cruce(enc.x, k)
        assert math.isclose(b_aux, 0.0, abs_tol=1e-12)
        assert math.isclose(xk_aux, esperado, abs_tol=1e-12)


def test_2_encuentros_23_y_24_exactos() -> None:
    """Test 2: encuentro 24 (k=23) en x ≈ 73,04 ± 0,01; encuentro 23 (k=22) en x ≈ 69,90 ± 0,01."""
    encuentros = calcular_encuentros()
    assert math.isclose(encuentros[22].x, 69.90, abs_tol=0.01)
    assert math.isclose(encuentros[23].x, 73.04, abs_tol=0.01)


def test_3_encuentros_alternan_sobre_rectas_desplazadas() -> None:
    """Test 3: encuentros alternan sobre y = x - 1/√2 (k par) e y = x + 1/√2 (k impar), tol ±0,001."""
    encuentros = calcular_encuentros()
    for enc in encuentros:
        if enc.indice_k % 2 == 0:
            esperado_y = enc.x - INV_RAIZ2
            assert enc.rama == "inferior"
        else:
            esperado_y = enc.x + INV_RAIZ2
            assert enc.rama == "superior"
        assert math.isclose(enc.y, esperado_y, abs_tol=0.001)
        assert math.isclose(float(curva_sen(enc.x)), enc.y, abs_tol=1e-12)
        assert math.isclose(float(curva_cos(enc.x)), enc.y, abs_tol=1e-12)


def test_4_separacion_inicial_en_menos_pi_cuartos_es_raiz_de_2() -> None:
    """Test 4: la separación en x = -π/4 es √2 ≈ 1,414 ± 0,001 y es la máxima posible."""
    sep = float(separacion_vertical(X_SEPARACION_MAX))
    assert math.isclose(sep, RAIZ2, abs_tol=0.001)
    assert math.isclose(sep, 1.414, abs_tol=0.001)

    malla = np.linspace(-math.pi, 75.0, 200000, dtype=np.float64)
    sep_max = float(np.max(separacion_vertical(malla)))
    assert sep_max <= RAIZ2 + 1e-12
    assert math.isclose(sep_max, sep, abs_tol=1e-9)


def test_5_cabezas_se_reencuentran_exactamente_en_cada_cruce() -> None:
    """Test 5: distancia entre ambas cabezas < 0,01 en el instante de cada uno de los 24 cruces."""
    estados = trayectoria_barrido(fps=FPS_SIMULACION)
    encuentros = calcular_encuentros(fps=FPS_SIMULACION)
    for enc in encuentros:
        est = estados[enc.cuadro_barrido]
        dist = math.hypot(est.x1 - est.x2, est.y1 - est.y2)
        assert dist < 0.01, f"Encuentro {enc.numero} con distancia excesiva: {dist}"
        assert math.isclose(est.x1, enc.x, abs_tol=1e-6)
        assert math.isclose(est.y1, enc.y, abs_tol=1e-6)


def test_6_velocidad_por_longitud_de_arco_igual() -> None:
    """Test 6: cociente de velocidades por longitud de arco entre 0,9 y 1,1 durante todo el barrido."""
    estados = trayectoria_barrido(fps=FPS_SIMULACION)
    for est in estados:
        assert est.v_arco_1 > 0.0
        assert est.v_arco_2 > 0.0
        assert 0.9 <= est.cociente_v_arco <= 1.1, (
            f"Cociente fuera de [0,9, 1,1] en cuadro {est.cuadro_barrido}: {est.cociente_v_arco}"
        )


def test_7_contador_llega_a_met_24() -> None:
    """Test 7: el contador alcanza «met 24» en la simulación y en el vídeo MP4."""
    estados = trayectoria_barrido(fps=FPS_SIMULACION)
    assert estados[0].encuentros_visibles == 0
    assert estados[-1].encuentros_visibles == 24

    assert RUTA_VIDEO.exists(), f"Falta el vídeo: {RUTA_VIDEO}"
    for t, zona_slices in (
        (34.5, (slice(360, 560), slice(700, 1020))),
        (39.0, (slice(360, 560), slice(680, 1020))),
    ):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
        ncc = _max_ncc_multiescala(
            lum[zona_slices],
            "met 24",
            (32, 34, 36, 38, 40, 42),
            negrita=True,
        )
        assert ncc > 0.68, f"No se detectó 'met 24' en t={t}s (ncc={ncc:.3f})"


def test_8_no_se_dibujan_rectas_auxiliares_y_eq_x_ni_desplazadas() -> None:
    """Test 8: no se dibujan las rectas y = x ni y = x ± 1/√2 en la gráfica."""
    assert RUTA_VIDEO.exists()
    estados = trayectoria_barrido(fps=FPS_SIMULACION)
    t_prueba = 18.0
    cuadro_b = int(round(t_prueba * FPS_SIMULACION))
    est = estados[cuadro_b]
    xmin, xmax = est.ventana_x
    ymin, ymax = est.ventana_y

    frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_prueba)
    left, bottom, width, height = CAJA_EJES_SIMULACION

    puntos_prohibidos: list[tuple[float, float]] = []
    for k in range(est.encuentros_visibles):
        xk = math.pi / 4.0 + k * math.pi
        y_opuesta = xk + INV_RAIZ2 if (k % 2 == 0) else xk - INV_RAIZ2
        for y_val in (xk, y_opuesta):
            if xmin + 0.6 < xk < xmax - 0.6 and ymin + 0.6 < y_val < ymax - 0.6:
                puntos_prohibidos.append((xk, y_val))

    assert len(puntos_prohibidos) >= 4
    for x_val, y_val in puntos_prohibidos:
        col = int(round((left + width * (x_val - xmin) / (xmax - xmin)) * 1080))
        y_from_bottom = (bottom + height * (y_val - ymin) / (ymax - ymin)) * 1920
        fila = int(round(1920 - y_from_bottom))
        parche = frame[fila - 3 : fila + 4, col - 3 : col + 4]
        assert float(np.median(parche)) < 35.0, (
            f"Posible recta auxiliar detectada en ({x_val:.2f}, {y_val:.2f}), mediana={np.median(parche)}"
        )


def test_9_video_formato_duracion_y_audio_real() -> None:
    """Test 9: el vídeo existe, dura 45,0 s, es 1080x1920, 30 fps y tiene audio real."""
    assert RUTA_VIDEO.exists(), f"Falta el vídeo: {RUTA_VIDEO}"
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(RUTA_VIDEO),
    ]
    info = json.loads(subprocess.check_output(cmd).decode("utf-8"))
    streams = info["streams"]
    v_streams = [s for s in streams if s["codec_type"] == "video"]
    a_streams = [s for s in streams if s["codec_type"] == "audio"]
    assert len(v_streams) == 1
    assert len(a_streams) == 1

    vs = v_streams[0]
    assert int(vs["width"]) == 1080
    assert int(vs["height"]) == 1920
    num, den = map(int, vs["avg_frame_rate"].split("/"))
    assert math.isclose(num / den, 30.0, abs_tol=0.05)
    assert int(vs["nb_frames"]) == int(round(DURACION_VIDEO_S * FPS_SIMULACION))

    duracion = float(info["format"]["duration"])
    assert math.isclose(duracion, 45.0, abs_tol=0.08)

    pcm = subprocess.check_output(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(RUTA_VIDEO),
            "-vn",
            "-f",
            "s16le",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-",
        ]
    )
    muestras = np.frombuffer(pcm, dtype=np.int16).astype(np.float64) / 32768.0
    rms = float(np.sqrt(np.mean(muestras**2)))
    assert rms > 0.02


def test_10_simulado_con_python_bajo_cabecera_y_logo_v2() -> None:
    """Test 10: «Simulado con Python» bajo cabecera (y ≈ 130–200, nunca en pie) y logo v2."""
    assert RUTA_VIDEO.exists()
    assert RUTA_LOGO.exists()
    logo_img = (
        Image.open(RUTA_LOGO)
        .convert("L")
        .resize((75, 75), Image.Resampling.LANCZOS)
    )
    tpl_logo = np.asarray(logo_img, dtype=np.float64)

    for t in (0.0, 5.0, 14.0, 22.0, 34.5, 39.0):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])

        zona_logo = lum[20:140, 20:150]
        ncc_logo = _correlacion_normalizada_max(zona_logo, tpl_logo)
        assert ncc_logo > 0.65, f"Logo v2 no detectado en cabecera t={t}s (ncc={ncc_logo:.3f})"

        zona_pastilla = lum[125:205, 30:420]
        ncc_pastilla = _max_ncc_multiescala(
            zona_pastilla, "Simulado con Python", (18, 20, 22, 24), negrita=True
        )
        assert ncc_pastilla > 0.70, (
            f"Falta pastilla bajo cabecera en t={t}s (ncc={ncc_pastilla:.3f})"
        )

        zona_pie = lum[1740:1915, 100:980]
        ncc_pie = _max_ncc_multiescala(
            zona_pie, "Simulado con Python", (18, 22, 26, 30), negrita=True
        )
        assert ncc_pie < 0.40, (
            f"Apareció 'Simulado con Python' en el pie en t={t}s (ncc={ncc_pie:.3f})"
        )


def test_11_veredicto_y_tarjeta_vino_final_solo_ultimos_3_segundos() -> None:
    """Test 11: veredicto en 36–42 s y tarjeta final vino #80001E solo en 42–45 s."""
    assert RUTA_VIDEO.exists()
    for t_antes in (6.0, 22.0, 39.0, 41.5):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_antes)
        borde_sup = frame[10:60, 10:1070].mean(axis=(0, 1))
        assert not (borde_sup[0] > 95 and borde_sup[1] < 25 and borde_sup[2] < 45), (
            f"Apareció fondo vino antes de 42 s en t={t_antes}s"
        )
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
        ncc_sub = _max_ncc_multiescala(
            lum[600:1600, :], "¡Suscríbete!", (56, 62, 66, 72), negrita=True
        )
        assert ncc_sub < 0.45, f"Apareció '¡Suscríbete!' antes de 42 s en t={t_antes}s"

    # En el veredicto (t=39,0 s) aparece 'Veredicto: 24 encuentros' y '1,414214'.
    f_ver = _extraer_fotograma_rgb(RUTA_VIDEO, 39.0)
    lum_ver = np.dot(f_ver[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
    ncc_ver = _max_ncc_multiescala(
        lum_ver[200:315, 40:1040],
        "Veredicto: 24 encuentros",
        (30, 32, 33, 34, 36),
        negrita=True,
    )
    ncc_sep = _max_ncc_multiescala(
        lum_ver[1100:1420, 150:930],
        "1,414214",
        (58, 62, 66, 70, 74),
        mono=True,
    )
    assert ncc_ver > 0.72, f"Falta encabezado de veredicto en t=39 s (ncc={ncc_ver:.3f})"
    assert ncc_sep > 0.78, f"Falta cifra '1,414214' en t=39 s (ncc={ncc_sep:.3f})"

    for t_final in (42.5, 43.5, 44.5):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_final)
        borde = frame[40:120, 40:1040].mean(axis=(0, 1))
        assert 105 <= borde[0] <= 150 and borde[1] < 20 and 15 <= borde[2] <= 45, (
            f"Fondo vino #80001E ausente en t={t_final}s: RGB={borde}"
        )
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
        ncc_sus = _max_ncc_multiescala(
            lum[750:1050, :], "¡Suscríbete!", (58, 62, 66, 70), negrita=True
        )
        ncc_lema = _max_ncc_multiescala(
            lum[950:1250, :], "Ciencia y tecnología", (46, 48, 50, 52, 54), negrita=True
        )
        ncc_reox = _max_ncc_multiescala(
            lum[1300:1550, :], "@reoxlab", (42, 46, 50, 54), negrita=True
        )
        assert ncc_sus > 0.65, f"Falta '¡Suscríbete!' en t={t_final}s (ncc={ncc_sus:.3f})"
        assert ncc_lema > 0.65, f"Falta lema en t={t_final}s (ncc={ncc_lema:.3f})"
        assert ncc_reox > 0.65, f"Falta '@reoxlab' en t={t_final}s (ncc={ncc_reox:.3f})"


def test_12_primer_fotograma_trenza_en_movimiento_sin_panel_codigo() -> None:
    """Test 12: primer fotograma con simulación en movimiento (trenza en marcha, no código)."""
    assert RUTA_VIDEO.exists()
    f_t0 = _extraer_fotograma_rgb(RUTA_VIDEO, 0.0)
    lum_t0 = np.dot(f_t0[..., :3].astype(np.float64), [0.299, 0.587, 0.114])

    ncc_preg = _max_ncc_multiescala(
        lum_t0[200:310, 40:1040],
        "¿Cuántas veces se encuentran dos curvas?",
        (24, 26, 28, 30, 32),
        negrita=True,
    )
    assert ncc_preg > 0.68, f"Falta la pregunta gancho en t=0 (ncc={ncc_preg:.3f})"

    zona_graf = f_t0[450:1550, 80:1000]
    menta = (zona_graf[..., 1] > 150) & (zona_graf[..., 2] > 140) & (zona_graf[..., 0] < 160)
    coral = (zona_graf[..., 0] > 180) & (zona_graf[..., 1] > 85) & (zona_graf[..., 2] < 130)
    assert int(np.sum(menta)) >= 40, "Falta la curva verde menta en movimiento en t=0"
    assert int(np.sum(coral)) >= 40, "Falta la curva coral en movimiento en t=0"

    ncc_cod_t0 = _max_ncc_multiescala(
        lum_t0[600:1300, 60:1020],
        "brecha = math.sin(x) - math.cos(x)",
        (22, 26, 28, 32),
        mono=True,
    )
    assert ncc_cod_t0 < 0.45, f"Apareció código en t=0 (ncc={ncc_cod_t0:.3f})"


def test_13_ausencia_de_leyenda_de_credito_en_fotogramas() -> None:
    """Test 13: ausencia total de leyenda de crédito o mención de audio en el vídeo."""
    assert RUTA_VIDEO.exists()
    for t_chk in (0.0, 22.0, 39.0, 43.5):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_chk)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
        for prohibido in ("Inspirado en matharium", "matharium", "@matharium", "Audio propio CC0 1.0"):
            ncc_proh = _max_ncc_multiescala(
                lum[1200:1900, :], prohibido, (18, 21, 24, 28), negrita=False
            )
            assert ncc_proh < 0.50, (
                f"Leyenda prohibida '{prohibido}' detectada en t={t_chk}s (ncc={ncc_proh:.3f})"
            )

    for ruta_prohibida in (BASE / "render.py", BASE / "README.md", BASE / "docs/publicacion.md"):
        texto = ruta_prohibida.read_text(encoding="utf-8").lower()
        assert "matharium" not in texto, f"Aparece 'matharium' en {ruta_prohibida.name}"
        assert "inspirado en" not in texto, f"Aparece 'inspirado en' en {ruta_prohibida.name}"


def test_14_fragmento_codigo_y_propiedades_analiticas_y_docstrings() -> None:
    """Test 14: fragmento de código 1–6 líneas a 20–24 s, monotonía y docstrings en español."""
    assert RUTA_VIDEO.exists()
    f_t22 = _extraer_fotograma_rgb(RUTA_VIDEO, 22.0)
    lum_t22 = np.dot(f_t22[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
    ncc_cod = _max_ncc_multiescala(
        lum_t22[700:1200, 70:1010],
        "brecha = math.sin(x) - math.cos(x)",
        (24, 26, 28, 30, 32),
        mono=True,
    )
    assert ncc_cod > 0.70, f"Falta fragmento de código en t=22 s (ncc={ncc_cod:.3f})"

    prop = verificar_monotonia_y_acotacion()
    assert prop["min_derivada_sen"] >= -1e-12
    assert prop["min_derivada_cos"] >= -1e-12
    assert prop["max_desviacion_sen_recta"] <= 1.0 + 1e-12
    assert prop["max_desviacion_cos_recta"] <= 1.0 + 1e-12
    assert prop["max_error_traslacion_pi_medios"] < 1e-12

    res = medir_resultados(fps=FPS_SIMULACION)
    assert res["cuadros_barrido"] == int(round(DURACION_BARRIDO_S * FPS_SIMULACION))
    assert len(res["encuentros"]) == NUM_ENCUENTROS  # type: ignore[arg-type]

    for nombre in ("simulacion.py", "audio.py", "render.py"):
        arbol = ast.parse((BASE / nombre).read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            if isinstance(nodo, (ast.FunctionDef, ast.ClassDef)):
                doc = ast.get_docstring(nodo)
                assert doc and len(doc.strip()) >= 15, f"Falta docstring en {nombre}:{nodo.name}"
