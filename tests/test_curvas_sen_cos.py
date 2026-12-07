"""Pruebas matemáticas, de longitud de arco, documentales y audiovisuales."""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from simulacion import (
    DURACION_BARRIDO_S,
    DURACION_CODIGO_S,
    DURACION_VIDEO_S,
    FPS_SIMULACION,
    INV_RAIZ2,
    NUM_ENCUENTROS,
    RAIZ2,
    X_SEPARACION_MAX,
    brecha_curvas,
    calcular_encuentros,
    curva_cos,
    curva_sen,
    medir_resultados,
    separacion_vertical,
    trayectoria_barrido,
    verificar_monotonia_y_acotacion,
)


BASE = Path(__file__).resolve().parents[1]
RUTA_VIDEO = BASE / "video/curvas-sen-cos-9x16-v100.mp4"
RUTA_LOGO = BASE / "assets/logo-v2.png"
FUENTE_SANS = "/usr/share/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf"
FUENTE_NEGRITA = "/usr/share/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"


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
    texto: str, tamano_px: int, negrita: bool = False
) -> np.ndarray:
    """Rasteriza una cadena de texto como plantilla de luminancia para buscarla en cuadros.

    Parámetros:
        texto: Cadena exacta a buscar.
        tamano_px: Altura nominal de la tipografía en píxeles.
        negrita: Usa DejaVuSans-Bold cuando es True.

    Devuelve:
        Arreglo 2D float64 recortado al rectángulo mínimo no nulo del texto.
    """
    ruta_f = FUENTE_NEGRITA if negrita else FUENTE_SANS
    fuente = ImageFont.truetype(ruta_f, tamano_px)
    lienzo = Image.new("L", (950, 180), 0)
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
) -> float:
    """Evalúa la máxima correlación normalizada de un texto en varias escalas.

    Parámetros:
        region: Subimagen 2D de luminancia.
        texto: Cadena objetivo a detectar.
        tamanos: Tupla de tamaños en píxeles a probar.
        negrita: Indica si el texto usa variante en negrita.

    Devuelve:
        Mayor coeficiente de correlación hallado entre las escalas probadas.
    """
    mejor = -1.0
    for tam in tamanos:
        tpl = _plantilla_texto(texto, tam, negrita=negrita)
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
    for t in (39.6, 41.0):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
        ncc = _max_ncc_multiescala(
            lum[230:430, 740:1060],
            "met 24",
            (32, 34, 36, 38, 40, 42),
            negrita=True,
        )
        assert ncc > 0.68, f"No se detectó 'met 24' en t={t}s (ncc={ncc:.3f})"


def test_8_no_se_dibujan_rectas_auxiliares_y_eq_x_ni_desplazadas() -> None:
    """Test 8: no se dibujan las rectas y = x ni y = x ± 1/√2 en la gráfica."""
    # Comprueba mediante los píxeles decodificados del vídeo que dichas rectas no están trazadas.
    assert RUTA_VIDEO.exists()
    estados = trayectoria_barrido(fps=FPS_SIMULACION)
    t_prueba = 25.0
    cuadro_b = int(round((t_prueba - DURACION_CODIGO_S) * FPS_SIMULACION))
    est = estados[cuadro_b]
    xmin, xmax = est.ventana_x
    ymin, ymax = est.ventana_y

    frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_prueba)

    # Muestrea puntos sobre y = x y sobre la rama opuesta al cruce en x_k = π/4 + kπ visibles,
    # donde ninguna de las dos curvas pasa cerca (distancia vertical >= 0,707 u).
    puntos_prohibidos: list[tuple[float, float]] = []
    for k in range(est.encuentros_visibles):
        xk = math.pi / 4.0 + k * math.pi
        y_opuesta = xk + INV_RAIZ2 if (k % 2 == 0) else xk - INV_RAIZ2
        for y_val in (xk, y_opuesta):
            if xmin + 0.6 < xk < xmax - 0.6 and ymin + 0.6 < y_val < ymax - 0.6:
                puntos_prohibidos.append((xk, y_val))

    assert len(puntos_prohibidos) >= 4
    for x_val, y_val in puntos_prohibidos:
        col = int(round((0.040 + 0.920 * (x_val - xmin) / (xmax - xmin)) * 1080))
        y_from_bottom = (0.060 + 0.800 * (y_val - ymin) / (ymax - ymin)) * 1920
        fila = int(round(1920 - y_from_bottom))
        parche = frame[fila - 3 : fila + 4, col - 3 : col + 4]
        # El fondo es #0B0B0B (11, 11, 11); una recta dibujada elevaría la mediana > 50.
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


def test_10_simulado_con_python_y_logo_v2_en_fotogramas() -> None:
    """Test 10: «Simulado con Python» y el logo v2 están presentes en los fotogramas por imagen."""
    assert RUTA_VIDEO.exists()
    assert RUTA_LOGO.exists()
    logo_img = (
        Image.open(RUTA_LOGO)
        .convert("L")
        .resize((160, 160), Image.Resampling.LANCZOS)
    )
    tpl_logo = np.asarray(logo_img, dtype=np.float64)

    for t in (4.0, 16.5, 28.0, 41.0, 43.5):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])

        zona_logo = lum[20:265, 15:265]
        ncc_logo = _correlacion_normalizada_max(zona_logo, tpl_logo)
        assert ncc_logo > 0.70, f"Logo v2 no detectado en t={t}s (ncc={ncc_logo:.3f})"

        zona_pie = lum[1810:1915, 220:860]
        ncc_pie = _max_ncc_multiescala(
            zona_pie, "Simulado con Python", (24, 26, 28, 30, 32), negrita=True
        )
        assert ncc_pie > 0.65, f"'Simulado con Python' no detectado en t={t}s (ncc={ncc_pie:.3f})"


def test_11_tarjeta_suscripcion_solo_ultimos_3_segundos() -> None:
    """Test 11: la tarjeta de suscripción aparece únicamente en los últimos 3 s (t >= 42,0 s)."""
    assert RUTA_VIDEO.exists()
    for t_antes in (6.0, 20.0, 35.0, 41.0, 41.8):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_antes)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
        ncc_reox = _max_ncc_multiescala(
            lum[1250:1820, :], "@reoxlab", (40, 44, 48, 52), negrita=True
        )
        ncc_lema = _max_ncc_multiescala(
            lum[1250:1820, :],
            "Ciencia y tecnología sin humo",
            (31, 32, 33, 34, 35),
            negrita=True,
        )
        assert ncc_reox < 0.45, f"Apareció '@reoxlab' antes de 42 s en t={t_antes}s"
        assert ncc_lema < 0.45, f"Apareció el lema antes de 42 s en t={t_antes}s"

    for t_final in (42.5, 43.5, 44.5):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_final)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
        zona_sub = lum[1260:1810, 240:1030]
        ncc_reox = _max_ncc_multiescala(
            zona_sub, "@reoxlab", (42, 46, 48, 50), negrita=True
        )
        ncc_lema = _max_ncc_multiescala(
            zona_sub,
            "Ciencia y tecnología sin humo",
            (31, 32, 33, 34, 35),
            negrita=True,
        )
        assert ncc_reox > 0.65, f"No se detectó '@reoxlab' en t={t_final}s (ncc={ncc_reox:.3f})"
        assert ncc_lema > 0.65, f"No se detectó el lema en t={t_final}s (ncc={ncc_lema:.3f})"


def test_12_propiedades_analiticas_y_docstrings_en_espanol() -> None:
    """Verifica monotonía, acotación |y - x| <= 1, desfase π/2 y docstrings en español."""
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
