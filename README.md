# curvas-sen-cos · Reox Lab (v1.1.0)

Simulación y visualización matemática en **Python** del par de curvas monótonas
$y = x - \sin x$ e $y = x - \cos x$, reparametrizadas por longitud de arco para
mostrar sus **24 encuentros** («met 24») hasta $x \approx 73{,}04$ en formato
vertical 9:16 (45,0 s, esqueleto maestro de 7 escenas).

**Simulado con Python**

## Discrepancia documentada (22 frente a 24)

El pie del original afirmaba 24 encuentros (uno cada $\pi$ radianes), pero el
vídeo duraba solo 15 s y mostraba **22 encuentros completos** (deteniéndose justo
antes del 23 en $x \approx 69{,}9$). Nuestra versión sigue la matemática del pie
y muestra **los 24 encuentros completos**, hasta $x = \pi/4 + 23\pi \approx 73{,}0420$
(el original mostraba 22 en 15 s; aquí van los 24 del pie, hasta
$x \approx 73{,}04$). Asimismo, **no** se dibujan las rectas
$y = x$ ni $y = x \pm 1/\sqrt{2}$ en la gráfica.

## Elección técnica y arquitectura

- **Motor gráfico elegido**: **Matplotlib** (`Agg` backend) combinado con
  **Pillow** (rasterización de código real con **Pygments** y logotipo v2) y
  **FFmpeg** (codificación H.264/AAC), canalizando fotogramas RGBA en memoria.
- [`simulacion.py`](simulacion.py): definición de $y = x - \sin x$ e
  $y = x - \cos x$, cuadratura Gauss-Legendre de 4 puntos anclada en
  $s(\pi/4) = 0$, localización por Brent de los 24 cruces, trayectoria PCHIP
  por longitud de arco ($v_1 / v_2 \approx 1{,}000000$) y cámara diagonal que
  llena el cuadro 9:16 sin franjas vacías.
- [`audio.py`](audio.py): síntesis aditiva estéreo propia en Python (colchones
  armónicos, pulsos graves en el «drop» de `met 1` y campanas cristalinas
  sincronizadas exactamente con los 24 encuentros), dedicada al dominio público
  **CC0 1.0 Universal** (sin muestras externas ni música con licencia ajena).
- [`render.py`](render.py): renderizador del vídeo vertical 9:16
  (`video/curvas-sen-cos-9x16-v110.mp4`, 45,0 s, 1080×1920, 30 fps) con
  esqueleto maestro de 7 escenas, pastilla «Simulado con Python» bajo la
  cabecera (`y ≈ 136–184`) y tarjeta final vino `#80001E`.
- [`tests/test_curvas_sen_cos.py`](tests/test_curvas_sen_cos.py): 14 pruebas de
  verificación matemática, velocidad por arco, docstrings en español e
  inspección audiovisual por imagen del MP4 decodificado.
- [`docs/publicacion.md`](docs/publicacion.md): borrador del texto de
  publicación con los números medidos y mención de música propia CC0 1.0.

## Parámetros finales del vídeo (v1.1.0)

- **Resolución, cadencia y duración**: `1080 × 1920` px (9:16), `30 fps`,
  `45,0 s` (`1 350` fotogramas), audio estéreo AAC `44 100 Hz` (`CC0 1.0`).
- **Esqueleto maestro de 7 escenas**:
  - `0,0 – 3,0 s` (**Gancho**): trenza ya en movimiento desde $x = -\pi/4$ con
    separación $\sqrt{2}$, contador `met 0` y pregunta en 1 línea
    «¿Cuántas veces se encuentran dos curvas?» (cero código).
  - `3,0 – 10,0 s` (**Referencia**): cota de brecha inicial máxima
    $\sqrt{2} \approx 1{,}414$ y primer encuentro «on the drop» en $x = \pi/4$
    (`t = 5,00 s`, `met 1`).
  - `10,0 – 20,0 s` (**Cambio**): ritmo acelerado cada $\Delta x = \pi$, cámara
    en alejamiento continuo y cruces alternos en $y = x \pm 1/\sqrt{2}$ (sin
    trazar rectas).
  - `20,0 – 24,0 s` (**Núcleo técnico**): fragmento fijo de 4 líneas reales de
    `brecha_y_cruce()` en `simulacion.py` sobre el barrido en curso.
  - `24,0 – 36,0 s` (**Contraste**): fase rápida hasta `met 24`
    ($x \approx 73{,}04$) con leyenda fija arriba a la izquierda desde `~met 9`.
  - `36,0 – 42,0 s` (**Veredicto**): respuesta con las cifras medidas (una
    cifra principal por plano de 2 s: `24`, `1,414214`, `73,0420`).
  - `42,0 – 45,0 s` (**Tarjeta final**): fondo vino `#80001E` a pantalla
    completa, «¡Suscríbete!» en dorado, «Ciencia y tecnología sin humo» en
    blanco y `@reoxlab` en dorado (sin leyenda de crédito ni mención de audio).
- **Ventana final de cámara**: `x ∈ [-2,2000; 79,4495]`, `y ∈ [-3,8000; 87,4731]`
  (llenando el cuadro diagonalmente desde `3,4` unidades al inicio).
- **Marca fija (0–42 s)**: logotipo v2 (`assets/logo-v2.png`) junto a `REOX LAB`
  en cabecera y pastilla «Simulado con Python» bajo la cabecera (`y ≈ 136–184`).

## Mediciones verificadas en Python

- **Separación inicial en $x = -\pi/4$**: $\sqrt{2} = 1{,}414214$ (máxima en $[-\pi, 75]$).
- **Velocidad por longitud de arco**:
  - Curva 1 ($y = x - \sin x$): mínima `0,0053`, media `3,1339`, máxima `28,2050` u/s.
  - Curva 2 ($y = x - \cos x$): mínima `0,0053`, media `3,1339`, máxima `28,2050` u/s.
  - Cociente $v_1 / v_2$ durante todo el barrido: `[0,999999; 1,000000]`.
  - Distancia máxima entre cabezas en los 24 cruces: `4,449e-09`.
- **Lista de los 24 encuentros medidos**:

| `met` | `k` | `x` medido | `y` medido | Rama | `t` vídeo (s) |
|---:|---:|---:|---:|:---|---:|
| 1 | 0 | 0,7854 | 0,0783 | `y = x - 1/√2` | 5,00 |
| 2 | 1 | 3,9270 | 4,6341 | `y = x + 1/√2` | 7,33 |
| 3 | 2 | 7,0686 | 6,3615 | `y = x - 1/√2` | 9,53 |
| 4 | 3 | 10,2102 | 10,9173 | `y = x + 1/√2` | 11,60 |
| 5 | 4 | 13,3518 | 12,6447 | `y = x - 1/√2` | 13,53 |
| 6 | 5 | 16,4934 | 17,2005 | `y = x + 1/√2` | 15,37 |
| 7 | 6 | 19,6350 | 18,9278 | `y = x - 1/√2` | 17,10 |
| 8 | 7 | 22,7765 | 23,4837 | `y = x + 1/√2` | 18,73 |
| 9 | 8 | 25,9181 | 25,2110 | `y = x - 1/√2` | 20,27 |
| 10 | 9 | 29,0597 | 29,7668 | `y = x + 1/√2` | 21,70 |
| 11 | 10 | 32,2013 | 31,4942 | `y = x - 1/√2` | 23,03 |
| 12 | 11 | 35,3429 | 36,0500 | `y = x + 1/√2` | 24,30 |
| 13 | 12 | 38,4845 | 37,7774 | `y = x - 1/√2` | 25,50 |
| 14 | 13 | 41,6261 | 42,3332 | `y = x + 1/√2` | 26,63 |
| 15 | 14 | 44,7677 | 44,0606 | `y = x - 1/√2` | 27,70 |
| 16 | 15 | 47,9093 | 48,6164 | `y = x + 1/√2` | 28,70 |
| 17 | 16 | 51,0509 | 50,3438 | `y = x - 1/√2` | 29,63 |
| 18 | 17 | 54,1925 | 54,8996 | `y = x + 1/√2` | 30,47 |
| 19 | 18 | 57,3341 | 56,6270 | `y = x - 1/√2` | 31,20 |
| 20 | 19 | 60,4757 | 61,1828 | `y = x + 1/√2` | 31,83 |
| 21 | 20 | 63,6173 | 62,9101 | `y = x - 1/√2` | 32,37 |
| 22 | 21 | 66,7588 | 67,4660 | `y = x + 1/√2` | 32,80 |
| 23 | 22 | 69,9004 | 69,1933 | `y = x - 1/√2` | 33,13 |
| 24 | 23 | 73,0420 | 73,7491 | `y = x + 1/√2` | 33,40 |

## Reproducción y pruebas

```bash
/home/rixuko/venvs/reoxlab-render/bin/python simulacion.py
MPLCONFIGDIR=/tmp/csc-mpl /home/rixuko/venvs/reoxlab-render/bin/python render.py
MPLCONFIGDIR=/tmp/csc-mpl /home/rixuko/venvs/reoxlab-render/bin/python -m pytest -v
```

- **Resultado de pytest**: `14/14` pruebas aprobadas.
- **MD5 de `video/curvas-sen-cos-9x16-v110.mp4`**: `c3eefc9bad8ef6896aefb79499759958`.
