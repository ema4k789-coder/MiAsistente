# Temporizador 555, PWM y Control de Potencia

## 1. El 555 en modo astable
Genera una onda cuadrada sin intervención del usuario. Fórmulas:
* Frecuencia: $f = \dfrac{1.44}{(R_1 + 2R_2)\,C}$.
* Tiempo en alto: $T_H = 0.693 (R_1 + R_2) C$.
* Tiempo en bajo: $T_L = 0.693 R_2 C$.
* Ciclo de trabajo: $D = \dfrac{R_1 + R_2}{R_1 + 2R_2}$.

Ejemplo: $R_1 = 1\,k\Omega$, $R_2 = 10\,k\Omega$, $C = 100\,nF$:
* $R_1 + 2R_2 = 21\,k\Omega$; $f = 1.44 / (21000 \cdot 100 \times 10^{-9}) \approx 686\text{ Hz}$.
* $D = 11 / 21 \approx 52\,\%$.

Con esta configuración el ciclo de trabajo nunca baja del 50 %. Para Duty menor se agrega un diodo en paralelo con $R_2$, o se usa un 555 CMOS.

Pines típicos: 1 masa, 4 reset, 5 control (0.01 $\mu F$ a masa), 6 umbral, 7 descarga, 8 alimentación (4.5 a 15 V).

## 2. PWM y potencia promedio
La modulación por ancho de pulso mantiene la frecuencia y varía el tiempo en alto. La tensión media sobre una carga resistiva es:
$$V_{media} = D \cdot V_{CC}$$
Ejemplo: $V_{CC} = 12\text{ V}$ y $D = 75\,\%$: $V_{media} = 9\text{ V}$; la corriente media en una carga de 10 $\Omega$ es 0.9 A.

La frecuencia se elige según la carga:
* LED y resistencias: 100 Hz a 5 kHz.
* Motores DC: 1 a 20 kHz (evitar rango audible).
* Fuentes conmutadas: 20 kHz a varios cientos de kHz.

## 3. Manejo de cargas inductivas
El transistor o MOSFET nunca se conecta directo a la bobina sin protección:
* Diodo volante en antiparalelo con la carga (1N4007 para relés, Schottky para PWM).
* Resistencia de compuerta de 100 $\Omega$ a 1 $k\Omega$ para limitar el pico de corriente del MOSFET.
* Verificar corriente y disipación: $P = I^2 R_{DS(on)}$ en el MOSFET, más las pérdidas de conmutación.

## 4. MOSFET como interruptor
* Canal N en baja: fuente a masa y carga al drenador; la compuerta se maneja con 10 V o con un driver si el microcontrolador entrega 3.3 V.
* Canal P en alta: más simple para cargas pequeñas, pero con lógica invertida.
* Verificar $V_{GS(th)}$, $R_{DS(on)}$ y tensión de avalanche.

## 5. Servomotores
Se controlan con pulsos de 50 Hz: 1.0 ms equivale a un extremo, 1.5 ms al centro y 2.0 ms al otro extremo. El ancho del pulso, no el duty promedio, define el ángulo.