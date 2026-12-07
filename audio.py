"""Síntesis de música instrumental propia bajo dominio público CC0 1.0.

Genera algorítmicamente en Python una pieza estéreo de 45,0 s mediante síntesis
aditiva (colchones armónicos, pulsos graves de «drop» y campanas cristalinas
sincronizadas exactamente con los 24 encuentros de las curvas), sin muestras
externas ni música con licencia ajena, dedicada a CC0 1.0 Universal.
"""

from __future__ import annotations

from pathlib import Path
import wave

import numpy as np

from simulacion import (
    DURACION_VIDEO_S,
    Encuentro,
    calcular_encuentros,
)


LICENCIA_AUDIO = "CC0 1.0 Universal (Dominio Público)"
OBRA_AUTOR = "Reox Lab · Síntesis aditiva algorítmica en Python (CC0 1.0)"


def nota_hz(semitonos_desde_la4: int) -> float:
    """Convierte un intervalo en semitonos respecto a La4 (440 Hz) a hercios.

    Parámetros:
        semitonos_desde_la4: Desplazamiento entero en semitonos respecto a La4.

    Devuelve:
        Frecuencia en hercios en temperamento igual de 12 tonos.
    """
    return 440.0 * (2.0 ** (semitonos_desde_la4 / 12.0))


def _mezclar_campana(
    buf_l: np.ndarray,
    buf_r: np.ndarray,
    t0: float,
    freq: float,
    dur: float,
    amp: float,
    pan: float,
    sr: int,
) -> None:
    """Añade una campana armónica aditiva con panorámica estéreo de potencia constante.

    Parámetros:
        buf_l: Búfer de muestras del canal izquierdo.
        buf_r: Búfer de muestras del canal derecho.
        t0: Instante de inicio en segundos.
        freq: Frecuencia fundamental en Hz.
        dur: Duración efectiva de la envolvente en segundos.
        amp: Amplitud pico normalizada.
        pan: Balance estéreo en [-1,0, +1,0].
        sr: Frecuencia de muestreo en Hz.
    """
    i0 = int(round(t0 * sr))
    n = int(round(dur * sr))
    if i0 < 0 or i0 >= len(buf_l) or n <= 0:
        return
    i1 = min(i0 + n, len(buf_l))
    t = np.arange(i1 - i0, dtype=np.float64) / sr
    ataque = np.minimum(t / 0.010, 1.0)
    caida = np.exp(-t * (4.2 / max(dur, 0.20)))
    onda = (
        0.64 * np.sin(2.0 * np.pi * freq * t)
        + 0.24 * np.sin(2.0 * np.pi * 2.0 * freq * t) * np.exp(-t * 3.0)
        + 0.12 * np.sin(2.0 * np.pi * 3.0 * freq * t) * np.exp(-t * 5.2)
    )
    senal = amp * ataque * caida * onda
    pan_acotado = float(np.clip(pan, -1.0, 1.0))
    gan_l = np.sqrt(0.5 * (1.0 - pan_acotado))
    gan_r = np.sqrt(0.5 * (1.0 + pan_acotado))
    buf_l[i0:i1] += senal * gan_l
    buf_r[i0:i1] += senal * gan_r


def _mezclar_pulso_grave(
    buf_l: np.ndarray,
    buf_r: np.ndarray,
    t0: float,
    freq_ini: float,
    freq_fin: float,
    dur: float,
    amp: float,
    sr: int,
) -> None:
    """Sintetiza un pulso percusivo grave centrado para marcar cada encuentro.

    Parámetros:
        buf_l: Búfer del canal izquierdo.
        buf_r: Búfer del canal derecho.
        t0: Instante de impacto en segundos.
        freq_ini: Frecuencia inicial del barrido tonal en Hz.
        freq_fin: Frecuencia base final en Hz.
        dur: Duración del golpe en segundos.
        amp: Amplitud del pulso.
        sr: Frecuencia de muestreo en Hz.
    """
    i0 = int(round(t0 * sr))
    n = int(round(dur * sr))
    if i0 < 0 or i0 >= len(buf_l) or n <= 0:
        return
    i1 = min(i0 + n, len(buf_l))
    t = np.arange(i1 - i0, dtype=np.float64) / sr
    # Barrido exponencial de frecuencia para crear cuerpo percusivo sin clic.
    freq_t = freq_fin + (freq_ini - freq_fin) * np.exp(-t * 28.0)
    fase = 2.0 * np.pi * np.cumsum(freq_t) / sr
    env = np.minimum(t / 0.004, 1.0) * np.exp(-t * (6.5 / max(dur, 0.15)))
    pulso = amp * env * (0.85 * np.sin(fase) + 0.15 * np.sin(2.0 * fase))
    buf_l[i0:i1] += pulso * 0.7071
    buf_r[i0:i1] += pulso * 0.7071


def _mezclar_colchon(
    buf_l: np.ndarray,
    buf_r: np.ndarray,
    t0: float,
    dur: float,
    freqs: tuple[float, ...],
    amp: float,
    sr: int,
) -> None:
    """Añade un colchón armónico cálido con desafinado estéreo sutil entre L y R.

    Parámetros:
        buf_l: Búfer del canal izquierdo.
        buf_r: Búfer del canal derecho.
        t0: Instante de inicio en segundos.
        dur: Duración del acorde en segundos.
        freqs: Frecuencias fundamentales de las voces en Hz.
        amp: Amplitud global del colchón.
        sr: Frecuencia de muestreo en Hz.
    """
    i0 = int(round(t0 * sr))
    n = int(round(dur * sr))
    if i0 < 0 or i0 >= len(buf_l) or n <= 0:
        return
    i1 = min(i0 + n, len(buf_l))
    t = np.arange(i1 - i0, dtype=np.float64) / sr
    dur_real = (i1 - i0) / float(sr)

    t_sub = min(0.55, 0.30 * dur_real)
    t_baj = min(0.85, 0.35 * dur_real)
    env = np.minimum(t / max(t_sub, 1e-4), 1.0) * np.minimum(
        np.maximum(dur_real - t, 0.0) / max(t_baj, 1e-4), 1.0
    )

    onda_l = np.zeros_like(t)
    onda_r = np.zeros_like(t)
    peso = 1.0 / max(len(freqs), 1)
    for idx, f in enumerate(freqs):
        desaf = 1.0 + (0.0016 if idx % 2 == 0 else -0.0016)
        onda_l += peso * (
            0.82 * np.sin(2.0 * np.pi * f * t)
            + 0.18 * np.sin(2.0 * np.pi * 2.0 * f * t)
        )
        onda_r += peso * (
            0.82 * np.sin(2.0 * np.pi * f * desaf * t)
            + 0.18 * np.sin(2.0 * np.pi * 2.0 * f * desaf * t)
        )

    buf_l[i0:i1] += amp * env * onda_l
    buf_r[i0:i1] += amp * env * onda_r


def generar_musica_cc0(
    ruta_wav: Path,
    duracion_s: float = DURACION_VIDEO_S,
    sr: int = 44100,
    encuentros: list[Encuentro] | None = None,
) -> Path:
    """Sintetiza la banda sonora completa de 45,0 s en formato WAV estéreo CC0 1.0.

    Estructura musical alineada con las fases del vídeo:
      - 0,0–12,0 s (código): colchones cálidos en Re menor/Fa mayor y arpegio suave.
      - 12,0–16,5 s (tensión previa): pulsos crecientes hacia el primer encuentro.
      - 16,5–39,5 s (24 encuentros): «drop» en met 1 y pulso + campana en cada cruce.
      - 40,0–45,0 s (brecha y cierre): acorde resolutivo sostenido hasta el silencio.

    Parámetros:
        ruta_wav: Ruta destino del archivo WAV PCM de 16 bits.
        duracion_s: Duración total de la pista en segundos (45,0 s).
        sr: Frecuencia de muestreo en Hz (44 100 Hz por defecto).
        encuentros: Lista opcional de los 24 encuentros con sus tiempos de vídeo.

    Devuelve:
        Ruta del archivo WAV generado tras comprobar su escritura completa.
    """
    if encuentros is None:
        encuentros = calcular_encuentros()

    n_muestras = int(round(duracion_s * sr))
    buf_l = np.zeros(n_muestras, dtype=np.float64)
    buf_r = np.zeros(n_muestras, dtype=np.float64)

    # Progresión armónica original (Re menor -> Sib maj7 -> Fa maj7 -> Do add9).
    acordes = [
        (0.0, 4.2, (-19, -7, -2, 2, 5), 0.22),
        (4.0, 4.2, (-23, -11, -2, 2, 5), 0.22),
        (8.0, 4.2, (-16, -4, 0, 5, 9), 0.22),
        (12.0, 4.6, (-21, -9, -2, 3, 7), 0.24),
        (16.5, 6.2, (-19, -7, -2, 2, 5, 9), 0.28),
        (22.5, 6.0, (-23, -11, -4, 2, 5, 10), 0.28),
        (28.5, 6.0, (-16, -4, 0, 5, 9, 12), 0.29),
        (34.5, 5.6, (-21, -9, -2, 3, 7, 10), 0.30),
        (40.0, 5.0, (-19, -7, -2, 2, 5, 9), 0.25),
    ]
    for t0, dur, notas, amp in acordes:
        freqs = tuple(nota_hz(n) for n in notas)
        _mezclar_colchon(buf_l, buf_r, t0, dur, freqs, amp, sr)

    # Arpegio introductorio suave sobre el desplazamiento de código (0-12 s).
    arpegio_intro = (-7, -2, 2, 5, 9, 5, 2, -2)
    for i in range(24):
        t = 0.35 + i * 0.48
        if t < 11.8:
            semi = arpegio_intro[i % len(arpegio_intro)]
            _mezclar_campana(buf_l, buf_r, t, nota_hz(semi), 0.90, 0.14, -0.35 + 0.70 * ((i % 4) / 3.0), sr)

    # Tensión previa al primer encuentro («build-up» 12,0 - 16,3 s).
    for i in range(9):
        t = 12.2 + i * 0.46
        _mezclar_pulso_grave(buf_l, buf_r, t, 86.0, 48.0, 0.24, 0.11 + 0.022 * i, sr)
        _mezclar_campana(buf_l, buf_r, t, nota_hz(-2 + i), 0.42, 0.10 + 0.015 * i, 0.0, sr)

    # Los 24 encuentros: cada cruce cae exactamente sobre un pulso y una campana armónica.
    escala_inf = (-2, 0, 2, 5, 7, 9)   # Rama inferior y = x - 1/√2 (k par)
    escala_sup = (5, 7, 9, 12, 14, 17)  # Rama superior y = x + 1/√2 (k impar)
    for enc in encuentros:
        t_beat = enc.tiempo_video_s
        es_drop = enc.indice_k == 0
        # En el primer encuentro («on the drop») el golpe subgrave es más profundo y presente.
        _mezclar_pulso_grave(
            buf_l,
            buf_r,
            t_beat,
            freq_ini=140.0 if es_drop else 112.0,
            freq_fin=46.0 if es_drop else 52.0,
            dur=0.45 if es_drop else 0.25,
            amp=0.42 if es_drop else 0.27,
            sr=sr,
        )
        if enc.indice_k % 2 == 0:
            semi = escala_inf[(enc.indice_k // 2) % len(escala_inf)]
            pan = -0.38
        else:
            semi = escala_sup[(enc.indice_k // 2) % len(escala_sup)]
            pan = 0.38
        _mezclar_campana(
            buf_l,
            buf_r,
            t_beat,
            nota_hz(semi),
            dur=1.10 if es_drop else 0.55,
            amp=0.30 if es_drop else 0.22,
            pan=pan,
            sr=sr,
        )

    # Cierre cristalino sobre la fórmula de la brecha (40,0 s) y la tarjeta final (42,0 s).
    for t_c, semi, pan in ((40.05, 9, -0.25), (40.35, 14, 0.25), (42.05, 5, -0.20), (42.45, 9, 0.20), (42.85, 14, 0.0)):
        _mezclar_campana(buf_l, buf_r, t_c, nota_hz(semi), 1.65, 0.18, pan, sr)

    # Limitador suave tipo tanh para evitar saturación y envolvente limpia de entrada/salida.
    mezcla = np.stack([buf_l, buf_r], axis=1)
    mezcla = 0.90 * np.tanh(mezcla * 1.55)

    fade_in = int(round(0.08 * sr))
    fade_out = int(round(0.60 * sr))
    mezcla[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    mezcla[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]

    pcm = np.clip(mezcla * 32767.0, -32768.0, 32767.0).astype(np.int16)
    ruta_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return ruta_wav
