# Texto de publicación sugerido · curvas-sen-cos (Reox Lab)

Dos curvas que siempre suben —$y = x - \sin x$ e $y = x - \cos x$— arrancan cerca de $x = -\pi/4$ con su separación vertical máxima, $\sqrt{2} \approx 1{,}414$, y se encuentran por primera vez «on the drop» en $x = \pi/4$.

A partir de ahí, aunque sus puntos avanzan a igual velocidad medida sobre su propia longitud de arco (el punto de la curva más plana adelanta en $x$ y el de la empinada se rezaga), vuelven a coincidir exactamente cada $\pi$ radianes, **24 veces** («met 24»), acelerando progresivamente:

$$\sin x - \cos x = \sqrt{2}\sin\!\left(x - \frac{\pi}{4}\right)$$

En nuestra simulación verificada en Python:
- Separación máxima inicial en $x = -\pi/4$: $\sqrt{2} = \mathbf{1{,}414214}$.
- Todos los cruces $x_k = \pi/4 + k\pi$ ($k = 0\dots 23$) caen alternadamente sobre $y = x - 1/\sqrt{2}$ ($k$ par) e $y = x + 1/\sqrt{2}$ ($k$ impar), sin dibujar dichas rectas en pantalla.
- Primer encuentro ($k = 0$): $x = 0{,}7854$, $y = 0{,}0783$.
- Encuentro 23 ($k = 22$): $x = 69{,}9004$, $y = 69{,}1933$.
- Encuentro 24 ($k = 23$): $x = \mathbf{73{,}0420}$, $y = 73{,}7491$.
- Cociente medido de velocidades por longitud de arco $v_1 / v_2 = 1{,}0000$ en todo el barrido.

**Nota de transparencia (22 vs 24):** el reel original de matharium dura solo 15 s y muestra 22 encuentros completos (deteniéndose justo antes del 23 en $x \approx 69{,}9$), aunque su pie habla de 24 encuentros; en nuestra versión de 45 s mostramos los **24 encuentros completos del pie**, hasta $x \approx 73{,}04$.

Simulado íntegramente en Python (`simulacion.py` + `render.py` con Matplotlib/Pillow/FFmpeg) y música propia sintetizada en Python bajo dominio público (CC0 1.0), sincronizada con cada uno de los 24 cruces.

Inspirado en matharium («Two curves, y = x − sin x and y = x − cos x»): https://www.facebook.com/reel/1923881822312194

Reox Lab · @reoxlab

#ReoxLab #Python #Matematicas #Trigonometria #Calculo #CienciaSinHumo
