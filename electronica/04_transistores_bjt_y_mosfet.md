# Transistores BJT y MOSFET: Amplificación y Conmutación

## 1. Transistores de Unión Bipolar (BJT: NPN y PNP)
Dispositivos controlados por corriente en la base:
$$I_E = I_B + I_C, \qquad I_C = \beta \cdot I_B = h_{FE} \cdot I_B \quad (\text{en zona activa})$$
* Terminales: Colector (C), Base (B), Emisor (E).
* Tensión de unión base-emisor: $V_{BE} \approx 0.7\text{ V}$ para silicio.

### Regiones de operación:
1. **Corte:** $I_B = 0 \implies I_C = 0$. El transistor actúa como interruptor abierto ($V_{CE} \approx V_{CC}$).
2. **Saturación:** La corriente de base es suficiente para forzar $V_{CE}$ a su valor mínimo ($V_{CE(sat)} \approx 0.1 \text{ a } 0.2\text{ V}$). Actúa como interruptor cerrado. Condición de saturación forzada: $I_B \ge \frac{I_C}{10}$.
3. **Zona Activa (Lineal):** Unión B-E en directa y B-C en inversa. Amplifica señales de audio y pequeña señal.

### Polarización por Divisor de Tensión (Punto Q estable frente a $\beta$):
* Tensión de base: $V_B = V_{CC} \cdot \frac{R_2}{R_1 + R_2}$.
* Tensión de emisor: $V_E = V_B - 0.7\text{ V}$.
* Corriente de colector: $I_C \approx I_E = \frac{V_E}{R_E}$.
* Tensión colector-emisor: $V_{CE} = V_{CC} - I_C (R_C + R_E)$.
* Para máxima excursión simétrica de señal sin recorte: diseñar para que $V_E \approx 0.1 \cdot V_{CC}$ y $V_{CE} \approx 0.5 \cdot V_{CC}$.

## 2. Transistores de Efecto de Campo Metal-Óxido (MOSFET)
Dispositivos controlados por tensión en la compuerta (Gate), con impedancia de entrada prácticamente infinita en corriente continua ($R_{in} > 10^{12}\,\Omega$):
* Terminales: Drenador (Drain, D), Compuerta (Gate, G), Fuente (Source, S).
* Tipo de enriquecimiento (Enhancement): normalmente apagado hasta que $V_{GS} > V_{GS(th)}$.

### Ventajas del MOSFET frente al BJT:
* Sin consumo de corriente estática de compuerta.
* Resistencia en conducción ultrabaja ($R_{DS(on)}$ típicamente entre $2\,\text{m}\Omega$ y $50\,\text{m}\Omega$), minimizando pérdidas térmicas $P = I_D^2 \cdot R_{DS(on)}$.
* Conmutación en nanosegundos (ideal para fuentes conmutadas PWM, inversores y control de motores DC).

### Precauciones de diseño con MOSFET:
1. **Carga capacitiva de compuerta ($C_{iss}$ / $Q_g$):** Aunque no consume corriente DC, requiere pulsos de corriente considerables durante las transiciones para cargar y descargar la capacitancia parasita $C_{GS}$. Usar un resistor de compuerta serie ($R_G \approx 10\,\Omega \text{ a } 47\,\Omega$) para amortiguar oscilaciones de alta frecuencia.
2. **Resistor de pull-down en Gate:** Colocar siempre un resistor de $10\,\text{k}\Omega$ a $100\,\text{k}\Omega$ entre Gate y Source para garantizar que el MOSFET permanezca apagado en el arranque o si la señal de control queda en alta impedancia (tri-state).
3. **Tensión de saturación completa:** Un MOSFET estándar requiere $V_{GS} = 10\text{ V}$ para alcanzar su mínima $R_{DS(on)}$. Para microcontroladores de 3.3V o 5V, usar exclusivamente MOSFETs con nivel lógico (*Logic-Level*, como IRLZ44N o AO3400).
