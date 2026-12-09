# SPEC — curvas-sen-cos v1.1.0 (RE-RENDER, esqueleto maestro)

## Contexto

Re-render de `curvas-sen-cos` v1.0.0 a v1.1.0. Triaje de la
v1.0.0 (fotogramas leídos t=2, t=20, t=32, t=43 en la VM,
45,000000 s, 1080×1920, 30 fps, h264 + AAC, md5
76824151bae614d10aecdb9c1669acde):

- **Panel de código completo 0–12 s al inicio** (simulacion.py,
  633 líneas, desplazamiento pasivo, «15 %» arriba a la derecha):
  viola el esqueleto maestro — ningún vídeo abre con código.
  Ahora: gancho con la trenza en movimiento desde t=0 y la
  pregunta encima; el código va solo como fragmento fijo de 1–6
  líneas a mitad del vídeo (20–24 s).
- **Leyenda de crédito EN EL VÍDEO**: la tarjeta final lleva
  «Inspirado en matharium · Audio propio CC0 1.0» — prohibida
  desde 2026-12-07 14:48. Hay que quitarla por completo del vídeo
  (la fuente queda solo en SPEC/README internos). La mención de
  audio («Audio propio CC0 1.0») va solo en docs/texto, NUNCA
  como pie dentro del vídeo. El texto de publicación NO lleva
  leyenda (correcto, se conserva así).
- **CONFORME: logo v2 gráfico en cabecera** (R circuito dorado,
  arriba a la izquierda, en los cuatro fotogramas). Se conserva.
- **Pastilla de herramienta en el pie, no bajo la cabecera**:
  «Simulado con Python» en y≈1870 en los cuatro fotogramas
  (bajo la UI de las apps). Ahora en pastilla bajo la cabecera
  (y ≈ 130–200, NUNCA en el pie).
- **Sin fragmento de código a mitad**: t=20 y t=32 son
  simulación pura (trenza con «met 3» y «met 12»). El núcleo
  técnico 20–24 s debe llevar 1–6 líneas reales del código,
  fijas, letra grande.
- **Sin veredicto separado 36–42 s**: a t=43 la tarjeta de
  resultados aparece en el mismo fotograma que la suscripción.
  Ahora veredicto 36–42 s y tarjeta final vino única 42–45 s.
- **Tarjeta final NO vino**: a t=43 resultados + suscripción en
  el mismo fotograma, fondo azul oscuro, sin «¡Suscríbete!» en
  dorado (solo @reoxlab + lema «Ciencia y tecnología sin humo»).
  Ahora: tarjeta única 42–45 s, fondo vino #80001E a pantalla
  completa, «¡Suscríbete!» en dorado, lema en blanco, @reoxlab
  en dorado.
- **Aire negro en la simulación**: a t=20 la trenza ocupa solo
  la mitad inferior del cuadro (~40 % de aire negro arriba) y a
  t=32 queda ~1/3 de aire negro abajo. Ahora la cámara encuadra
  para que la trenza llene el cuadro 9:16 en todo momento
  (ventana que sigue a las cabezas en diagonal y se aleja
  continuo, sin franjas vacías arriba ni abajo).
- **Duración 45,0 s CORRECTA**: se conserva (45,0 s exactos).
- **Números CONFORMES y NO cambian** (verificados en los
  fotogramas): separación inicial √2 = 1,414214 (máxima
  posible); 24 cruces («met 24»), cada Δx = π; k=0: x = 0,7854;
  k=23: x = 73,0420; k=22: x = 69,90; cociente de velocidades
  por arco v₁/v₂ ∈ [1,0000; 1,0000].
- **Música**: el vídeo dice «Audio propio CC0 1.0» — a verificar
  en el repo que la pista es sintetizada propia CC0 1.0 y está
  documentada; si no lo es, sustituirla por música propia CC0
  (replicar `soundtrack()` de `pong-ia/render.py`).
- **Sin #cfd**: correcto, no es vídeo de fluidos; el texto no lo
  lleva.

Los números medidos NO cambian. El texto de publicación se
conserva tal cual (ver «Revisión de leyenda de crédito» abajo).
**Publica lun 8 feb 2027 16:00 CST en las 5 redes.**

Repo: `/home/rixuko/curvas-sen-cos` (rama `dev`, remoto
`origin` Gitea `fpena/curvas-sen-cos`). Entorno Skynet: venv
`/home/rixuko/venvs/reoxlab-render`. Logo v2:
`/home/rixuko/logo-v2.png`.

## Revisión de leyenda de crédito (texto de publicación)

El texto dice: «El pie del original decía 24; el vídeo solo
mostraba 22. Aquí van los 24». **Decisión: NO es leyenda de
crédito, es contenido y se conserva.** Criterio (el mismo de
`agujero-negro` y `pickups-tailgate`): comparar cifras medidas
contra la referencia (22 frente a 24) es contenido; nombrar al
autor con @handle («Inspirado en matharium») es leyenda. La
frase no nombra a ningún autor, no dice «Inspirado en…», no
lleva enlace al reel original: solo documenta la discrepancia
22 frente a 24 que este vídeo resuelve midiendo los 24
encuentros. La fuente (matharium, reel 1923881822312194) queda
solo en SPEC/README internos. La leyenda real era la del vídeo
(«Inspirado en matharium» en la tarjeta final) y se quita.

## Entrega

- Vídeo: `video/curvas-sen-cos-9x16-v110.mp4` (o la ruta de
  entrega del repo), **45,0 s exactos**, 1080×1920, 30 fps, h264,
  **con pista de audio real** (música propia CC0, sin voz
  genérica, sin narración).
- Español en pantalla, **una cifra por plano**, coma decimal.
- Sin leyenda de crédito al autor original en el vídeo ni en el
  README/texto (la fuente queda solo en docs internos).
- Toda función nueva o tocada lleva comentario/docstring en español.
- Tests en verde (pytest del proyecto).
- Commit en `dev` + push a `origin/dev`. Informe con HEAD, tests,
  md5 del vídeo y números medidos.

## Esqueleto maestro (45 s, guía §2.3)

Capas fijas: logo v2 (gráfico) en cabecera desde el fotograma 0
junto a `REOX LAB`; pastilla «Simulado con Python» bajo la
cabecera (y ≈ 130–200, NUNCA en el pie); simulación a cuadro
completo 9:16, paneles grandes sin aire vacío; música propia CC0;
zonas seguras libres.

1. **0–3 s — Gancho:** la trenza YA en movimiento desde el
   fotograma 0 (las dos curvas dibujándose desde x = −π/4 con
   separación √2, cabezas móviles, contador «met 0» en marcha),
   con la pregunta en grande encima (1 línea): «¿Cuántas veces
   se encuentran dos curvas?». Cero código. Nada de panel de
   código.
2. **3–10 s — Referencia:** el barrido avanza con la cámara
   siguiéndolo en diagonal; la brecha inicial √2 ≈ 1,414
   (la máxima) en pantalla; primer encuentro «on the drop» en
   x = π/4; contador «met 1»; una cifra por plano.
3. **10–20 s — Cambio:** el ritmo acelera como en el original
   (de ~1 encuentro/s a ~0,25–0,33 s por encuentro); la cámara
   se aleja continuo (ventana ~3 → ~70); los encuentros caen
   alternadamente sobre y = x − 1/√2 y y = x + 1/√2 (el texto
   en pantalla lo dice, las rectas NO se dibujan).
4. **20–24 s — Núcleo técnico:** sobre la simulación, fragmento
   FIJO de 1–6 líneas clave del código real, letra grande, sin
   recortar (p. ej. la identidad de la brecha
   `sin x − cos x = √2·sin(x − π/4)` y/o `x_k = π/4 + kπ`).
   El archivo completo queda en el repo y enlazado en la
   descripción.
5. **24–36 s — Contraste:** la trenza completa en fase rápida
   hasta «met 24» (x ≈ 73,04); punto blanco permanente + anillo
   gris expansivo en cada encuentro; leyenda fija arriba a la
   izquierda desde ~met 9; la cámara muestra toda la trenza.
6. **36–42 s — Veredicto:** se responde la pregunta inicial con
   los números medidos: 24 encuentros, cada Δx = π; separación
   inicial √2 = 1,414214, la máxima; último encuentro en
   x ≈ 73,04 (k=23); el original mostraba 22 en 15 s, aquí van
   los 24 del pie. Una cifra principal por plano, con su
   contexto.
7. **42–45 s — Tarjeta final (3 s, diseño único):** fondo vino
   `#80001E` a pantalla completa, «¡Suscríbete!» en dorado, lema
   «Ciencia y tecnología sin humo» en blanco, `@reoxlab` en
   dorado. Solo al final; el veredicto ya terminó. Sin pie de
   crédito, sin mención de audio dentro del vídeo.

## Números (NO cambian; medidos en Python)

- Brecha: (x − sin x) − (x − cos x) = sin x − cos x =
  √2·sin(x − π/4). Cero cuando x = π/4 + kπ (k = 0, 1, 2, …).
- Encuentros (k = 0…23): x_k = π/4 + kπ; y_k = x_k − 1/√2 si k
  es par, y_k = x_k + 1/√2 si k es impar, alternadamente.
  Primer encuentro (k = 0): x ≈ 0,785, y ≈ 0,078. Encuentro 23
  (k = 22): x ≈ 69,90. Encuentro 24 (k = 23): x ≈ 73,04.
- Separación inicial: en x = −π/4 las curvas están a √2 ≈
  1,414, la máxima; después la brecha oscila entre −√2 y +√2
  y se anula en cada encuentro.
- Ambas curvas solo suben (derivadas 1 − cos x ≥ 0 y
  1 + sin x ≥ 0) y nunca se alejan más de 1 de la recta
  y = x. Además, x − cos x es x − sin x desplazada π/2 a lo
  largo de esa recta.
- Movimiento por longitud de arco: los dos puntos avanzan a la
  misma velocidad (aprox.) medida sobre su propia curva, NO a
  la misma x. Entre encuentros el punto de la curva más plana
  avanza más en x y el de la empinada se rezaga, y se
  reencuentran exactamente en cada cruce.
- Herramienta: Python.

## Qué quitar respecto a v1.0.0

- El panel de código completo 0–12 s al inicio (ahora gancho con
  la trenza en movimiento desde t=0 y la pregunta encima; el
  código va solo como fragmento fijo 20–24 s).
- La leyenda «Inspirado en matharium · Audio propio CC0 1.0» de
  la tarjeta final (quitarla por completo del vídeo; la fuente
  queda solo en docs internos; la mención de audio va solo en
  docs/texto).
- La pastilla «Simulado con Python» del pie (ahora bajo la
  cabecera, y ≈ 130–200).
- La tarjeta final azul oscuro con resultados + suscripción en el
  mismo fotograma y sin «¡Suscríbete!» (ahora veredicto 36–42 s
  y tarjeta vino única 42–45 s).
- El aire negro arriba/abajo durante el barrido (ahora la cámara
  encuadra la trenza a cuadro completo en todo momento).
- La instrucción de la SPEC v1.0.0 de decir «inspirado en
  matharium» en el README y en el texto de publicación (retirada;
  la fuente queda solo en SPEC/README internos, sin «Inspirado
  en…» ni @handle ni enlace al reel).

## Tests (pytest, todos en verde; los de la v1.0.0 se conservan)

1. Hay exactamente 24 encuentros, en x_k = π/4 + kπ (k = 0…23),
   tolerancia ±0,01.
2. El encuentro 24 (k = 23) está en x ≈ 73,04 ± 0,01; el 23
   (k = 22) en x ≈ 69,90 ± 0,01.
3. Los encuentros caen alternadamente en y = x − 1/√2 (k par) y
   en y = x + 1/√2 (k impar), tolerancia ±0,001.
4. La separación inicial en x = −π/4 es √2 ≈ 1,414 ± 0,001
   (la máxima).
5. Las cabezas se reencuentran exactamente en cada cruce:
   distancia entre ambas < 0,01 en el instante del encuentro.
6. La velocidad por longitud de arco de ambos puntos es (aprox.)
   igual: cociente de velocidades por arco entre 0,9 y 1,1
   durante todo el barrido.
7. El contador llega a «met 24».
8. No se dibuja la recta y = x ni las rectas y = x ± 1/√2.
9. El vídeo existe, dura 45,0 s, es 1080×1920, 30 fps y tiene
   audio real.
10. «Simulado con Python» y el logo v2 están presentes en los
    fotogramas (verificar por imagen, no por texto del código);
    la pastilla está bajo la cabecera (y ≈ 130–200), NO en el
    pie.
11. La tarjeta de suscripción aparece solo en los últimos 3 s
    (fondo vino #80001E, «¡Suscríbete!» dorado).
12. Primer fotograma con simulación en movimiento (trenza en
    marcha, NO panel de código).
13. Ausencia de leyenda de crédito en los fotogramas (sin
    «Inspirado», sin autor, sin @handle del original).
14. Fragmento de código 1–6 líneas presente a 20–24 s.

## Render

Reutilizar el modelo y el render de la v1.0.0 adaptando duraciones
y escenas al esqueleto de arriba (la simulación y los números no
cambian). Música: verificar que la pista es sintetizada propia
CC0 1.0 y está documentada en el README; si no, sustituirla por
música propia CC0 (replicar `soundtrack()` de
`pong-ia/render.py`) y documentarla.
Graphify en `graphify-out/` (se ignora en git).

## Verificación antes de entregar

- `ffprobe`: 1080×1920, 30 fps, 45,0 s, pista de audio presente.
- Fotogramas leídos: t≈0 (gancho en movimiento), t≈22 (núcleo
  técnico con fragmento de código), t≈39 (veredicto), t≈43,5
  (tarjeta vino única).
- `md5sum` del vídeo anotado en el informe.
- `git log --oneline -3` y `git status` limpio tras el push;
  HEAD = origin/dev.
- Crons (SOLO tras verificar, los actualiza el coordinador):
  IG/Threads `publish-curvas-sen-cos-ig-threads` (8 feb 16:00)
  a v1.1.0. FB/YT (`schedule-curvas-sen-cos-fb-yt-jan11`,
  dispara lun 11 ene 20:00) y X (`schedule-curvas-sen-cos-x-jan11`,
  dispara lun 11 ene 20:00): si el re-render termina antes de
  que disparen, el coordinador los actualiza a v1.1.0; si no,
  programarán la v1.0.0.
