# SPEC — curvas-sen-cos v1.0.0 (Reox Lab)

## Objetivo
CONSTRUIR (no verificar) un vídeo Reox Lab de 45,0 s que replique en **Python**
el reel de matharium «Two curves, y = x − sin x and y = x − cos x» (Facebook
reel 1923881822312194, publicado 28 nov 2026 01:02 CST, 5.596 reacciones,
46 comentarios, 393 compartidos; pie: «Two curves, y = x − sin x and
y = x − cos x, start as far apart as they ever get, √2, and meet for the
first time on the drop. After that they meet once every π, 24 times, each
meeting on a beat. Their gap is sin x − cos x = √2 sin(x − π/4), which is
zero whenever x = π/4 + kπ, so the meetings land alternately on
y = x − 1/√2 and y = x + 1/√2. Both curves only ever climb and never stray
more than 1 from y = x, and x − cos x is just x − sin x slid π/2 down that
line. Sound on.»).
Nuestra versión es Python real, con la trenza completa y los mismos números,
pero con marca Reox Lab, los 24 encuentros y música propia. La publicación
la hace el agente principal, no este trabajo.

## Lo que muestra el original (verificado por navegador el 7 dic 2026)
- 15 s por vuelta, en bucle continuo. Vertical 9:16, fondo casi negro
  (#0B0B0B), rejilla fina gris oscuro y ejes x = 0 e y = 0 más claros. Sin
  título, tarjeta inicial/final, firma ni logo dentro del vídeo.
- Curvas: y = x − sin x verde menta / turquesa (aprox. #7AC3B0) e
  y = x − cos x coral / salmón (aprox. #E87A5C). Línea fina continua
  (2–3 px), punto sólido en cada cabeza y rastro permanente: al final se ve
  la trenza completa. NO se dibujan la recta y = x ni las rectas
  y = x − 1/√2 ni y = x + 1/√2, aunque los encuentros caen alternadamente
  sobre las dos últimas.
- Movimiento clave: los puntos NO comparten la misma x; avanzan a velocidad
  (aprox.) igual por longitud de arco. Entre encuentros, el punto de la
  curva más plana adelanta en x y el de la empinada se rezaga; coinciden
  exactamente en cada cruce. Cada encuentro deja un punto blanco permanente
  mientras está en ventana y un anillo gris expansivo que se desvanece.
  Contador arriba a la derecha, en coral: «met N».
- Cronología (tiempos leídos del reproductor):
  0:00 — cabezas cerca de x = −π/4, separación vertical √2, la máxima.
  0:04–0:05 — primer encuentro, «on the drop», en x = π/4, y = π/4 − 1/√2.
  Después acelera: alrededor de 1 encuentro/s al principio y 0,25–0,33 s
  por encuentro al final. 0:07 met 3; 0:08 met 4; 0:11 met 11; 0:12 met 14;
  0:13 met 18; 0:15 met 22 (cabezas x ≈ 68).
- Cámara: sigue las cabezas en diagonal y se aleja continuamente; ventana
  de ~3 unidades al inicio y ~70 al final, mostrando toda la trenza.
  Etiquetas: siguen a las cabezas al principio; hacia el encuentro 9
  desaparecen y desde el 12–13 quedan como leyenda fija arriba a la
  izquierda.
- En pantalla solo aparecen «y = x − sin x», «y = x − cos x» y «met N».
  √2, la identidad de la brecha, x = π/4 + kπ, las rectas desplazadas y el
  «24» están solo en el pie.
- Audio: sin narración ni subtítulos; Facebook no mostró título ni artista.
  Una comentarista identificó la canción como Keane, «Somewhere Only We
  Know», pero NO está verificado. NO usar nada de eso.
- DISCREPANCIA CENTRAL (verificada): el pie afirma 24 encuentros, pero el
  vídeo muestra 22 completos. El encuentro 23, en x ≈ 69,9, está a punto de
  ocurrir; el 24, en x ≈ 73,0, no se alcanza. El original se queda corto
  porque dura solo 15 s.

## DECISIÓN CLAVE: seguir el PIE, no el vídeo
- Nuestra versión muestra los 24 encuentros completos, hasta x ≈ 73,04.
  Tenemos 45 s; el original se cortó a los 15 s. Documentar la discrepancia
  en el README y en el texto de publicación: «el original muestra 22
  encuentros en 15 s; aquí van los 24 del pie, hasta x ≈ 73,04».
- NO dibujar la recta y = x ni las y = x ± 1/√2 (el original tampoco las
  dibuja); los encuentros caen sobre ellas matemáticamente y el texto en
  pantalla lo dice, pero las rectas no se trazan.

## Qué debe construir este trabajo
Repo `fpena/curvas-sen-cos` en Magi, rama `dev`. Python (matplotlib o
pygame; elegir una y documentarla). Todo el código con funciones comentadas
en español (qué hace, parámetros, qué devuelve y lo no obvio). Graphify en
`graphify-out/` (se ignora en git).

### Matemática (verificable por tests)
- Brecha: (x − sin x) − (x − cos x) = sin x − cos x = √2·sin(x − π/4).
  La brecha es cero cuando x = π/4 + kπ (k = 0, 1, 2, …).
- Encuentros (k = 0…23): x_k = π/4 + kπ; y_k = x_k − 1/√2 si k es par,
  y_k = x_k + 1/√2 si k es impar, alternadamente. Primer encuentro (k = 0):
  x ≈ 0,785, y ≈ 0,078. Encuentro 23 (k = 22): x ≈ 69,90. Encuentro 24
  (k = 23): x ≈ 73,04.
- Separación inicial: en x = −π/4 las curvas están a √2 ≈ 1,414, la máxima
  separación; después la brecha oscila entre −√2 y +√2 y se anula en cada
  encuentro.
- Ambas curvas solo suben (derivadas 1 − cos x ≥ 0 y 1 + sin x ≥ 0) y nunca
  se alejan más de 1 de la recta y = x. Además, x − cos x es x − sin x
  desplazada π/2 a lo largo de esa recta.
- Movimiento por longitud de arco: los dos puntos avanzan a la misma
  velocidad (aprox.) medida sobre su propia curva, NO a la misma x. La
  implementación reparametriza cada curva por su longitud de arco
  (longitud acumulada numérica) y avanza ambas cabezas con el mismo ds/dt;
  entre encuentros el punto de la curva más plana avanza más en x y el de
  la empinada se rezaga, y se reencuentran exactamente en cada cruce.

### Vídeo (45,0 s, 1080×1920, 30 fps)
- 0–12 s: panel de código con desplazamiento por TODO el archivo fuente real
  (el programa Python completo, no solo unas líneas), con sintaxis legible.
- 12–40 s: la trenza completa hasta «met 24» (x ≈ 73,04), con el contador
  «met N» arriba a la derecha en coral, punto blanco permanente + anillo
  gris expansivo en cada encuentro, etiquetas pegadas a las cabezas hasta
  ~met 8 y luego leyenda fija arriba a la izquierda, cámara que sigue las
  cabezas en diagonal y aleja el zoom continuo (ventana ~3 → ~70). El ritmo
  acelera como en el original (de ~1 encuentro/s a ~0,25–0,33 s por
  encuentro), con los últimos encuentros en fase rápida.
- 40–42 s: la trenza completa fija con el contador en «met 24» y la
  fórmula de la brecha (sin x − cos x = √2·sin(x − π/4)) en pantalla.
- 42–45 s: tarjeta de resultado con los números medidos (separación inicial
  √2, 24 encuentros, último en x ≈ 73,04) y tarjeta de suscripción.
- Marca fija: logo v2 de circuito dorado visible en la pastilla superior
  todo el tiempo (`assets/logo-v2.png`), título «Dos curvas que se
  encuentran 24 veces», «Simulado con Python» abajo en todos los
  fotogramas, tarjeta de suscripción solo al final («Ciencia y tecnología
  sin humo» + @reoxlab).
- Todo en español y sistema métrico. Música sintetizada propia, dedicada al
  dominio público (CC0 1.0), documentada (sin música con licencia ajena;
  NO la canción que una comentarista atribuye a Keane).
- Audio OBLIGATORIO (el vídeo no puede ser mudo).
- Advertencia de honestidad: los números del original (encuentros, √2) se
  verifican calculándolos en nuestra construcción; nunca se presentan los
  números del original como medidos por nosotros. La discrepancia 22 frente
  a 24 se documenta y se resuelve a favor del pie, con los 24 encuentros
  medidos.

### Tests exigidos (pytest, todos en verde)
1. Hay exactamente 24 encuentros, en x_k = π/4 + kπ (k = 0…23),
   tolerancia ±0,01.
2. El encuentro 24 (k = 23) está en x ≈ 73,04 ± 0,01; el 23 (k = 22) en
   x ≈ 69,90 ± 0,01.
3. Los encuentros caen alternadamente en y = x − 1/√2 (k par) y en
   y = x + 1/√2 (k impar), tolerancia ±0,001.
4. La separación inicial en x = −π/4 es √2 ≈ 1,414 ± 0,001 (la máxima).
5. Las cabezas se reencuentran exactamente en cada cruce: distancia entre
   ambas < 0,01 en el instante del encuentro.
6. La velocidad por longitud de arco de ambos puntos es (aprox.) igual:
   cociente de velocidades por arco entre 0,9 y 1,1 durante todo el
   barrido.
7. El contador llega a «met 24».
8. No se dibuja la recta y = x ni las rectas y = x ± 1/√2.
9. El vídeo existe, dura 45,0 s, es 1080×1920, 30 fps y tiene audio real.
10. «Simulado con Python» y el logo v2 están presentes en los fotogramas
    (verificar por imagen, no por texto del código).
11. La tarjeta de suscripción aparece solo en los últimos 3 s.

### Entrega
- Commit en `dev` + push a `origin/dev`.
- Vídeo en `video/curvas-sen-cos-9x16-v100.mp4`.
- Informe con: HEAD, tests (n/n), md5 del vídeo, parámetros finales
  (colores, duración de cada fase, ventana final), la lista de los 24
  encuentros medidos (x, y) y la velocidad por arco de cada cabeza.
- Decir «inspirado en matharium» en el README y en el texto de
  publicación, con el enlace al reel.
