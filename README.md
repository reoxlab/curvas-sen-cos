# curvas-sen-cos · Reox Lab (v1.0.0)

Simulación y visualización matemática en **Python** del par de curvas monótonas
$y = x - \sin x$ e $y = x - \cos x$, reparametrizadas por longitud de arco para
mostrar sus **24 encuentros** («met 24») hasta $x \approx 73{,}04$ en formato
vertical 9:16 (45,0 s).

Inspirado en matharium («Two curves, y = x − sin x and y = x − cos x»):
https://www.facebook.com/reel/1923881822312194

**Simulado con Python**

## Discrepancia documentada (22 frente a 24)

El pie del reel original afirma 24 encuentros (uno cada $\pi$ radianes), pero el
vídeo dura solo 15 s y muestra **22 encuentros completos** (deteniéndose justo
antes del 23 en $x \approx 69{,}9$). Nuestra versión sigue la matemática del pie
y muestra **los 24 encuentros completos**, hasta $x = \pi/4 + 23\pi \approx 73{,}0420$
(el original muestra 22 encuentros en 15 s; aquí van los 24 del pie, hasta
$x \approx 73{,}04$). Asimismo, fiel al original, **no** se dibujan las rectas
$y = x$ ni $y = x \pm 1/\sqrt{2}$ en la gráfica.

## Elección técnica y arquitectura

- **Motor gráfico elegido**: **Matplotlib** (`Agg` backend) combinado con
  **Pillow** (rasterización del código fuente con **Pygments** y recorte del
  logotipo v2) y **FFmpeg** (codificación H.264/AAC). Se eligió Matplotlib por
  el control preciso de los ejes adaptativos durante el paneo diagonal y zoom
  out continuo, los efectos de contorno y la tubería directa RGBA sin archivos
  temporales de fotogramas.
- [`simulacion.py`](simulacion.py): definición de $y = x - \sin x$ e
  $y = x - \cos x$, cuadratura Gauss-Legendre de 4 puntos para las tablas de
  longitud de arco acumulada ancladas en $s(\pi/4) = 0$, localización por Brent
  de los 24 cruces y trayectoria PCHIP fotograma a fotograma con igual velocidad
  por arco ($v_1 / v_2 = 1{,}000000$).
- [`audio.py`](audio.py): síntesis aditiva estéreo propia en Python (colchones
  armónicos, pulsos graves en el «drop» y campanas cristalinas sincronizadas
  exactamente con los 24 encuentros), dedicada al dominio público **CC0 1.0
  Universal** (sin muestras externas ni música con licencia ajena).
- [`render.py`](render.py): renderizador del vídeo vertical 9:16
  (`video/curvas-sen-cos-9x16-v100.mp4`, 45,0 s, 1080×1920, 30 fps).
- [`tests/test_curvas_sen_cos.py`](tests/test_curvas_sen_cos.py): 12 pruebas de
  verificación matemática, velocidad por arco, docstrings en español e
  inspección audiovisual por imagen del MP4 decodificado.
- [`docs/publicacion.md`](docs/publicacion.md): borrador del texto de
  publicación con los números medidos y el enlace al reel original.

## Parámetros finales del vídeo

- **Resolución, cadencia y duración**: `1080 × 1920` px (9:16), `30 fps`,
  `45,0 s` (`1 350` fotogramas), audio estéreo AAC `44 100 Hz` (`CC0 1.0`).
- **Duración de cada fase**:
  - `0,0 – 12,0 s` (`12,0 s`): desplazamiento completo por todo `simulacion.py` (`632` líneas reales) con resaltado de sintaxis.
  - `12,0 – 40,0 s` (`28,0 s`): trazado por longitud de arco desde $x_{\text{medio}} = -\pi/4$ ($x_1 = -1{,}1034$, $x_2 = -0{,}4674$) hasta más allá del encuentro 24 ($x_{23} = 73{,}0420$), acelerando de `1,400 s` (`met 1 → 2`) a `0,267 s` (`met 23 → 24`), con etiquetas pegadas a las cabezas hasta `met 8` y leyenda fija arriba a la izquierda desde `met 12–13`.
  - `40,0 – 42,0 s` (`2,0 s`): trenza completa fija con el contador en `met 24` y la fórmula de la brecha $\sin x - \cos x = \sqrt{2}\cdot\sin(x - \pi/4)$.
  - `42,0 – 45,0 s` (`3,0 s`): tarjeta de resultados medidos en Python y tarjeta exclusiva de suscripción (`@reoxlab` + «Ciencia y tecnología sin humo»).
- **Ventana final de cámara**: `x ∈ [-2,2000; 74,8749]` (`77,07` unidades de ancho), `y ∈ [-19,9992; 99,1504]` (desde `3,2` unidades al inicio del barrido).
- **Marca fija (0–45 s)**: logotipo v2 (`assets/logo-v2.png`) en la pastilla superior con el título «Dos curvas que se encuentran 24 veces» y pie fijo «Simulado con Python» en todos los fotogramas.
- **Colores principales**:
  - Fondo general / gráfica: `#050609` / `#0B0B0B`
  - Rejilla cartesiana / ejes $x=0, y=0$: `#1E2025` / `#6A7382`
  - Curva $y = x - \sin x$: verde menta `#7AC3B0`
  - Curva $y = x - \cos x$ y contador `met N`: coral `#E87A5C`
  - Puntos permanentes / anillos de encuentro: `#FFFFFF` / `#B4BCC8`
  - Identidad Reox Lab: oro `#CCA757` / `#FFD166` sobre azul oscuro `#0B1120`

## Mediciones verificadas en Python

- **Separación inicial en $x = -\pi/4$**: $\sqrt{2} = 1{,}414214$ (máxima en $[- \pi, 75]$).
- **Velocidad por longitud de arco**:
  - Curva 1 ($y = x - \sin x$): mínima `0,2453`, media `4,0363`, máxima `27,7214` u/s.
  - Curva 2 ($y = x - \cos x$): mínima `0,2453`, media `4,0363`, máxima `27,7214` u/s.
  - Cociente $v_1 / v_2$ durante todo el barrido: `[1,000000; 1,000000]`.
  - Distancia máxima entre cabezas en los 24 cruces: `4,449e-09`.
- **Lista de los 24 encuentros medidos**:

| `met` | `k` | `x` medido | `y` medido | Rama | `t` vídeo (s) |
|---:|---:|---:|---:|:---|---:|
| 1 | 0 | 0,7854 | 0,0783 | `y = x - 1/√2` | 16,50 |
| 2 | 1 | 3,9270 | 4,6341 | `y = x + 1/√2` | 17,90 |
| 3 | 2 | 7,0686 | 6,3615 | `y = x - 1/√2` | 19,30 |
| 4 | 3 | 10,2102 | 10,9173 | `y = x + 1/√2` | 20,70 |
| 5 | 4 | 13,3518 | 12,6447 | `y = x - 1/√2` | 22,10 |
| 6 | 5 | 16,4934 | 17,2005 | `y = x + 1/√2` | 23,47 |
| 7 | 6 | 19,6350 | 18,9278 | `y = x - 1/√2` | 24,80 |
| 8 | 7 | 22,7765 | 23,4837 | `y = x + 1/√2` | 26,10 |
| 9 | 8 | 25,9181 | 25,2110 | `y = x - 1/√2` | 27,37 |
| 10 | 9 | 29,0597 | 29,7668 | `y = x + 1/√2` | 28,60 |
| 11 | 10 | 32,2013 | 31,4942 | `y = x - 1/√2` | 29,80 |
| 12 | 11 | 35,3429 | 36,0500 | `y = x + 1/√2` | 30,93 |
| 13 | 12 | 38,4845 | 37,7774 | `y = x - 1/√2` | 32,03 |
| 14 | 13 | 41,6261 | 42,3332 | `y = x + 1/√2` | 33,07 |
| 15 | 14 | 44,7677 | 44,0606 | `y = x - 1/√2` | 34,03 |
| 16 | 15 | 47,9093 | 48,6164 | `y = x + 1/√2` | 34,93 |
| 17 | 16 | 51,0509 | 50,3438 | `y = x - 1/√2` | 35,77 |
| 18 | 17 | 54,1925 | 54,8996 | `y = x + 1/√2` | 36,53 |
| 19 | 18 | 57,3341 | 56,6270 | `y = x - 1/√2` | 37,23 |
| 20 | 19 | 60,4757 | 61,1828 | `y = x + 1/√2` | 37,83 |
| 21 | 20 | 63,6173 | 62,9101 | `y = x - 1/√2` | 38,37 |
| 22 | 21 | 66,7588 | 67,4660 | `y = x + 1/√2` | 38,80 |
| 23 | 22 | 69,9004 | 69,1933 | `y = x - 1/√2` | 39,17 |
| 24 | 23 | 73,0420 | 73,7491 | `y = x + 1/√2` | 39,43 |

## Reproducción y pruebas

```bash
python3 simulacion.py
MPLCONFIGDIR=/tmp/csc-mpl python3 render.py
MPLCONFIGDIR=/tmp/csc-mpl python3 -m pytest -v
```

- **Resultado de pytest**: `12/12` pruebas aprobadas.
- **MD5 de `video/curvas-sen-cos-9x16-v100.mp4`**: `76824151bae614d10aecdb9c1669acde`.
