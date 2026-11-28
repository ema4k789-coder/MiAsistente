# Semiconductores, Diodos y Fuentes de Alimentación

## 1. La Unión PN y el Diodo Semiconductor
Unión de silicio tipo P (exceso de huecos) y tipo N (exceso de electrones libres) que crea una zona de deplexión con barrera de potencial intrínseca:
* Silicio estándar: $V_D \approx 0.6 \text{ V} \text{ a } 0.7 \text{ V}$.
* Diodos Schottky: Unión metal-semiconductor con caída reducida de $V_D \approx 0.2 \text{ V} \text{ a } 0.35 \text{ V}$ y conmutación ultrarrápida (sin tiempo de recuperación inversa por portadores minoritarios).
* Ecuación de Shockley: $I_D = I_S \left( e^{\frac{q V_D}{\eta k T}} - 1 \right)$.

## 2. Tipos Especiales de Diodos
* **Diodo Zener:** Diseñado para operar en la región de ruptura inversa por efecto Zener o avalancha. Mantiene una tensión constante $V_Z$ frente a variaciones de corriente. Usado como referencia de voltaje o regulador elemental en derivación.
  * Resistencia limitadora: $R_s = \frac{V_{in} - V_Z}{I_Z + I_L}$.
* **Diodos de recuperación rápida (Fast Recovery / Ultra Fast):** Imprescindibles en fuentes conmutadas (SMPS) e inversores para evitar pérdidas térmicas en alta frecuencia.
* **Diodo Flyback (Rueda libre):** Conectado en antiparalelo con cargas inductivas (bobinas de relés, motores DC) para disipar la fuerza contraelectromotriz (fem inducida $V = -L \frac{di}{dt}$) al abrir el circuito, protegiendo transistores de conmutación.

## 3. Rectificación y Filtrado de Corriente Alterna (AC a DC)

### Rectificador de Onda Completa en Puente (Puente de Graetz):
Utiliza 4 diodos dispuestos en puente para aprovechar ambos semiciclos de la onda senoidal:
$$V_{pico(DC)} = V_{pico(AC)} - 2 V_D = V_{rms} \cdot \sqrt{2} - 1.4\text{ V}$$
La frecuencia de rizado resultante a la salida del puente es el doble de la frecuencia de red ($2 \times 50\text{ Hz} = 100\text{ Hz}$ o $2 \times 60\text{ Hz} = 120\text{ Hz}$).

### Cálculo del Capacitor de Filtrado:
La tensión de rizado pico a pico ($V_{rizado}$) depende de la corriente de carga $I_{DC}$ y la capacidad $C$:
$$V_{rizado(p-p)} \approx \frac{I_{DC}}{2 f \cdot C} \quad \Longleftrightarrow \quad C \ge \frac{I_{DC}}{2 f \cdot V_{rizado}}$$
* Ejemplo de dimensionado: con 1 A de carga, red de 50 Hz y rizado de 1 V en onda completa se necesitan $C = 1/(2 \cdot 50 \cdot 1) = 10\,000 \mu\text{F}$. La capacidad crece proporcional a la corriente y disminuye si se acepta más rizado.

## 4. Regulación Lineal de Voltaje
* **Reguladores fijos de 3 terminales (Familia 78xx / 79xx):** 7805 (+5V), 7812 (+12V), 7912 (-12V).
  * Caída de tensión mínima de dropout: $V_{in} - V_{out} \ge 2.5\text{ V}$.
  * Disipación de calor: $P_{disp} = (V_{in} - V_{out}) \cdot I_L$. Si supera 1 W, es obligatorio disipador térmico.
* **Regulador ajustable LM317:**
  Tensión de salida fijada por dos resistores externos y referencia interna de 1.25 V:
  $$V_{out} = 1.25\text{ V} \cdot \left( 1 + \frac{R_2}{R_1} \right) + I_{adj} \cdot R_2 \quad (\text{con } R_1 \approx 240\,\Omega)$$
