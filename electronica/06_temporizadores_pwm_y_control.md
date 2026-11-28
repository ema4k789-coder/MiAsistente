# Temporización con 555, Modulación PWM y Control de Potencia

## 1. El Temporizador NE555
Circuito integrado analógico-digital de temporización universal compuesto por:
* Un divisor resistivo interno de 3 resistencias de $5\,\text{k}\Omega$ que fija referencias a $\frac{1}{3} V_{CC}$ y $\frac{2}{3} V_{CC}$.
* Dos comparadores de tensión y un flip-flop RS interno.
* Un transistor interno de descarga (pin 7) y etapa de salida push-pull (pin 3) capaz de entregar o absorber hasta 200 mA.

### Modo Astable (Generador de pulsos / oscilador libre):
El capacitor se carga a través de $R_A + R_B$ y se descarga a través de $R_B$:
* Tiempo en alto ($T_H$): $T_H = 0.693 \cdot (R_A + R_B) \cdot C$.
* Tiempo en bajo ($T_L$): $T_L = 0.693 \cdot R_B \cdot C$.
* Período total ($T$): $T = T_H + T_L = 0.693 \cdot (R_A + 2 R_B) \cdot C$.
* Frecuencia de oscilación:
$$f = \frac{1.44}{(R_A + 2 R_B) \cdot C}$$
* Ciclo de trabajo (*Duty Cycle*): $D = \frac{R_A + R_B}{R_A + 2 R_B}$ (siempre $> 50\%$; para obtener $< 50\%$ se coloca un diodo en paralelo con $R_B$).

### Modo Monoestable (Generador de un pulso temporizado por disparo externo):
Al recibir un flanco negativo en el pin de disparo (pin 2 por debajo de $\frac{1}{3} V_{CC}$):
$$T_{pulso} = 1.1 \cdot R \cdot C$$

## 2. Modulación por Ancho de Pulsos (PWM - Pulse Width Modulation)
Técnica para controlar la potencia entregada a cargas analógicas (motores DC, lámparas, calefactores) mediante una señal digital conmutada a alta frecuencia:
* Período de la señal: $T$.
* Tiempo en estado activo (alto): $T_{on}$.
* Ciclo de trabajo: $D = \frac{T_{on}}{T} \times 100\%$.
* Voltaje promedio entregado a la carga:
$$V_{avg} = D \cdot V_{CC}$$

### Ventaja de eficiencia energética del PWM:
En regulación lineal con transistor, este disipa $(V_{in} - V_{out}) \cdot I$, perdiendo energía en calor. En PWM, el transistor conmuta entre corte ($I = 0 \implies P = 0$) y saturación ($V_{CE} \approx 0 \implies P \approx 0$), alcanzando eficiencias superiores al 90%.

## 3. Puentes H para Inversión de Giro en Motores DC
Circuito formado por 4 interruptores (transistores MOSFET o BJT) dispuestos en topología "H":
* Conmutando los transistores opuestos en diagonal ($Q_1$ y $Q_4$), la corriente atraviesa el motor en un sentido (giro horario).
* Conmutando la diagonal contraria ($Q_2$ y $Q_3$), la corriente se invierte (giro antihorario).
* Regla de seguridad crítica: **Nunca encender dos transistores del mismo lado vertical al mismo tiempo** (Shoot-Through), ya que provocaría un cortocircuito directo entre $V_{CC}$ y masa, destruyendo los transistores en microsegundos.
