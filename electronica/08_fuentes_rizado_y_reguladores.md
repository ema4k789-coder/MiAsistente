# Fuentes de Alimentación: Rizado y Regulación

## 1. Tensión de rizado con filtro capacitivo
El capacitor se carga en los picos y se descarga durante el resto del ciclo. La tensión de rizado pico a pico vale:
* Rectificador de onda completa: $V_{rizado(p-p)} \approx \dfrac{I_{DC}}{2 f C}$.
* Rectificador de media onda: $V_{rizado(p-p)} \approx \dfrac{I_{DC}}{f C}$.

Ejemplo: $I_{DC} = 100\text{ mA}$, $C = 1000\,\mu F$, red de 50 Hz:
* Onda completa: $V_{rizado} = 0.1 / (2 \cdot 50 \cdot 0.001) = 0.1 / 0.1 = 1\text{ V}$.
* Media onda: $V_{rizado} = 0.1 / (50 \cdot 0.001) = 2\text{ V}$.

La tensión continua aproximada a la salida es $V_{DC} \approx V_{pico} - V_{rizado}/2$, menos la caída de los diodos.

Para elegir el capacitor se despeja:
$$C \ge \frac{I_{DC}}{2 f\, V_{rizado}} \quad (\text{onda completa})$$

Ejemplo: 1 A de carga y 1 V de rizado a 50 Hz con onda completa: $C \ge 1 / (2 \cdot 50 \cdot 1) = 0.01\text{ F} = 10\,000\,\mu F$.

Regla práctica: el capacitor crece proporcional a la corriente y baja cuanto mayor sea la capacidad. Conviene un margen del 25 % y verificar la corriente de pico al encender. Usar capacitores de tensión nominal mayor que $V_{pico}$ (por ejemplo 25 V para 12 V AC).

## 2. Reguladores lineales fijos 78xx / 79xx
* Familia 7805 (+5 V), 7812 (+12 V); 79xx para tensiones negativas.
* Caída mínima de tensión (dropout): $V_{in} - V_{out} \ge 2.5\text{ V}$.
* Disipación: $P = (V_{in} - V_{out}) \cdot I_L$.
* Si $P$ supera 1 W, usar disipador. Encapsulado TO-220 con lámina y grasa térmica.
* Capacitores recomendados: 0.33 $\mu F$ a la entrada y 0.1 $\mu F$ a la salida para estabilidad.

Ejemplo: 7805 con entrada de 12 V y carga de 500 mA: $P = (12 - 5) \cdot 0.5 = 3.5\text{ W}$; necesita disipador y el rendimiento es bajo (58 %). Para esa diferencia conviene una fuente conmutada.

## 3. Regulador ajustable LM317
La tensión de salida se fija con dos resistencias:
$$V_{out} = 1.25\left(1 + \frac{R_2}{R_1}\right) + I_{adj} R_2$$
Con $R_1 = 240\,\Omega$ y $R_2 = 720\,\Omega$: $V_{out} \approx 1.25 (1 + 3) = 5\text{ V}$.
* Dropout aproximado: 2 a 3 V.
* Disipación: $P = (V_{in} - V_{out}) \cdot I_L +$ consumo propio (unos 5 mA).
* Necesita capacitores de entrada y salida y, para cargas inductivas, diodo de protección.

## 4. Protecciones básicas
* Fusible en serie con la entrada (valor según consumo).
* Diodo de protección contra polaridad inversa o MOV contra picos de red.
* Descarga del capacitor con resistencia de sangrado cuando la tensión es peligrosa.
* Separar la etapa de potencia de la señal y cuidar la masa (punto único de tierra).

## 5. Fuentes conmutadas (SMPS)
Más eficientes (80 a 95 %) y compactas, pero generan ruido de alta frecuencia y exigen filtros y layout cuidadoso. Para un primer diseño didáctico conviene transformador + puente + filtro + regulador lineal; para cargas grandes, una fuente conmutada comercial verificada.