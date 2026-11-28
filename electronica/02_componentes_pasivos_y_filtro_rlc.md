# Componentes Pasivos: Resistores, Capacitores, Inductores y Resonancia

## 1. Resistores
Componentes lineales que limitan la corriente.
* **Series comerciales estándar:** Series E12 (10% de tolerancia: 10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82) y E24 (5% de tolerancia: 10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91).
* **Efectos parásitos a alta frecuencia:** Inductancia parásita serie en resistores bobinados y capacitancia parásita entre espiras.

## 2. Capacitores (Condensadores)
Almacenan energía eléctrica en un campo electrostático:
$$Q = C \cdot V, \qquad i(t) = C \cdot \frac{dv(t)}{dt}, \qquad E = \frac{1}{2} C V^2$$

### Reactancia Capacitiva ($X_C$):
Oposición del capacitor al flujo de corriente alterna. A mayor frecuencia, menor reactancia:
$$X_C = \frac{1}{2 \pi f C} \quad \text{[ohmios, } \Omega\text{]}$$
* En corriente continua ($f = 0$ Hz), $X_C \to \infty$ (se comporta como circuito abierto).
* A alta frecuencia ($f \to \infty$), $X_C \to 0$ (se comporta como cortocircuito).

### Tecnologías dieléctricas:
* **Electrolíticos de aluminio:** Alta capacidad por volumen ($\mu\text{F}$ a mF), polarizados, usados en desacoplo de fuentes de alimentación de baja frecuencia.
* **Cerámicos multicapa (MLCC):** No polarizados, baja resistencia serie equivalente (ESR), ideales para desacoplo de alta frecuencia (100 nF cerca de pines de alimentación de circuitos integrados).
* **Película de poliéster / polipropileno:** Excelente linealidad y muy baja distorsión, estándar en audio de alta fidelidad y cruce de vías (*crossovers* de altavoces).

## 3. Inductores (Bobinas)
Almacenan energía en un campo magnético:
$$v(t) = L \cdot \frac{di(t)}{dt}, \qquad E = \frac{1}{2} L I^2$$

### Reactancia Inductiva ($X_L$):
Oposición al paso de corriente alterna que aumenta linealmente con la frecuencia:
$$X_L = 2 \pi f L \quad \text{[ohmios, } \Omega\text{]}$$
* En corriente continua ($f = 0$ Hz), $X_L = 0$ (se comporta como cortocircuito ideal).
* A alta frecuencia ($f \to \infty$), $X_L \to \infty$ (se comporta como circuito abierto).

## 4. Circuitos RLC y Frecuencia de Resonancia
Cuando un inductor y un capacitor se combinan en serie o paralelo, sus reactancias se cancelan a una frecuencia específica llamada frecuencia de resonancia $f_0$:
$$X_L = X_C \quad \Longleftrightarrow \quad 2\pi f_0 L = \frac{1}{2\pi f_0 C} \quad \Longleftrightarrow \quad f_0 = \frac{1}{2\pi \sqrt{L C}}$$

* **Factor de Calidad ($Q$):** Mide la selectividad y la pérdida de energía del circuito resonante:
$$Q = \frac{\omega_0 L}{R} = \frac{1}{\omega_0 C R}$$
* A mayor $Q$, más estrecho y selectivo es el ancho de banda del filtro resonante ($\Delta f = f_0 / Q$).
