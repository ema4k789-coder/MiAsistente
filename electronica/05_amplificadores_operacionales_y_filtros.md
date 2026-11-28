# Amplificadores Operacionales y Filtros Activos

## 1. Características del Amplificador Operacional (Op-Amp)
El amplificador operacional es un amplificador diferencial de muy alta ganancia con dos entradas: inversora ($-$) y no inversora ($+$):
$$V_{out} = A_{OL} \cdot (V_+ - V_-)$$

### Modelo Ideal frente a Real:
* Ganancia en lazo abierto: $A_{OL} \to \infty$ (en la práctica $\sim 100\text{ dB a } 120\text{ dB}$).
* Impedancia de entrada: $Z_{in} \to \infty$ (en la práctica $1\,\text{M}\Omega \text{ a } 10^{12}\,\Omega$ en entradas JFET como TL072/TL082).
* Impedancia de salida: $Z_{out} = 0$ (en la práctica $10\,\Omega \text{ a } 100\,\Omega$).
* Corriente de polarización en terminales de entrada: $I_+ = I_- = 0$.

### Principio de la Masa Virtual (Tierra Virtual):
Cuando existe realimentación negativa y el op-amp opera en zona lineal (sin saturar a las fuentes de alimentación), la diferencia de tensión entre entradas se anula:
$$V_+ \approx V_-$$

## 2. Configuraciones Fundamentales con Realimentación Negativa

### Amplificador Inversor:
La señal entra por el terminal negativo a través de $R_{in}$, y $R_f$ realimenta la salida:
$$V_{out} = - V_{in} \cdot \left( \frac{R_f}{R_{in}} \right), \qquad Z_{in} = R_{in}$$

### Amplificador No Inversor:
La señal entra directamente por el terminal positivo, manteniendo una impedancia de entrada altísima:
$$V_{out} = V_{in} \cdot \left( 1 + \frac{R_f}{R_1} \right), \qquad Z_{in} \approx \infty$$

### Seguidor de Tensión (Búfer de Ganancia Unitaria):
Con $R_f = 0$ y entrada por el terminal positivo ($A_v = +1$):
$$V_{out} = V_{in}$$
Aísla etapas de alta impedancia de fuentes débiles (como pastillas de guitarra o sensores piezoeléctricos) de etapas de baja impedancia posteriores sin pérdida de señal por efecto de carga.

### Amplificador Sumador Inversor:
Suma ponderada de múltiples canales de audio o señales analógicas:
$$V_{out} = - R_f \cdot \left( \frac{V_1}{R_1} + \frac{V_2}{R_2} + \dots + \frac{V_n}{R_n} \right)$$

## 3. Comparador con Histéresis (Trigger de Schmitt)
Cuando se usa un Op-Amp con realimentación positiva, se eliminan las oscilaciones causadas por ruido en señales analógicas lentas:
* Umbral superior: $V_{TH} = V_{ref} + \Delta V$.
* Umbral inferior: $V_{TL} = V_{ref} - \Delta V$.
* Ventana de histéresis: $V_H = V_{TH} - V_{TL}$.

## 4. Filtros Activos de Audio (Topología Sallen-Key)
Permiten pendientes de atenuación de segundo orden (-12 dB/octava o -40 dB/década) sin usar inductores voluminosos.

### Filtro Pasa-Bajos Sallen-Key de 2º Orden:
Frecuencia de corte a -3 dB:
$$f_c = \frac{1}{2 \pi \sqrt{R_1 R_2 C_1 C_2}}$$
Si se eligen componentes iguales $R_1 = R_2 = R$ y $C_1 = 2 C_2$ (para respuesta plana Butterworth con $Q = 0.707$):
$$f_c = \frac{1}{2 \pi R C \sqrt{2}}$$
* Se utiliza universalmente en etapas de antialiasing previas a conversores ADC y filtros reconstructores posteriores a DACs de audio.
