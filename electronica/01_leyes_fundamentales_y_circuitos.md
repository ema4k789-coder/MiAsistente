# Leyes Fundamentales y Análisis de Circuitos

## 1. Ley de Ohm y Potencia Eléctrica
La Ley de Ohm establece la relación lineal fundamental entre la diferencia de potencial (tensión $V$ en voltios), la corriente eléctrica ($I$ en amperios) y la resistencia ($R$ en ohmios):
$$V = I \cdot R \quad \Longleftrightarrow \quad I = \frac{V}{R} \quad \Longleftrightarrow \quad R = \frac{V}{I}$$

La potencia eléctrica disipada en forma de calor por efecto Joule se calcula mediante:
$$P = V \cdot I = I^2 \cdot R = \frac{V^2}{R} \quad \text{[vatios, W]}$$

### Consideraciones prácticas de diseño:
* Siempre dimensionar la potencia nominal de los resistores al doble de la potencia calculada para evitar sobrecalentamiento y derivas térmicas (factor de seguridad del 100%).
* Los resistores estándar de película metálica soportan típicamente 0.25 W (1/4 W) o 0.5 W (1/2 W).

## 2. Leyes de Kirchhoff
Son la base del análisis sistemático de circuitos en corriente continua (DC) y corriente alterna (AC).

### Primera Ley de Kirchhoff (Ley de Corrientes / LCK):
En cualquier nodo de un circuito eléctrico, la suma algebraica de las corrientes que entran es exactamente igual a la suma de las corrientes que salen:
$$\sum I_{\text{entrantes}} = \sum I_{\text{salientes}} \quad \Longleftrightarrow \quad \sum_{k=1}^n I_k = 0$$

### Segunda Ley de Kirchhoff (Ley de Voltajes / LVK):
En cualquier lazo o malla cerrada de un circuito, la suma algebraica de todas las caídas de tensión es igual a la suma de las fuentes de fuerza electromotriz:
$$\sum_{k=1}^m V_k = 0$$

## 3. Divisores de Tensión y Corriente

### Divisor de Tensión Resistivo:
Permite obtener una fracción de la tensión de entrada mediante dos resistores en serie:
$$V_{out} = V_{in} \cdot \frac{R_2}{R_1 + R_2}$$
* **Impedancia de salida:** Vista desde los terminales de salida, la impedancia equivalente es $Z_{out} = R_1 \parallel R_2 = \frac{R_1 \cdot R_2}{R_1 + R_2}$.
* **Efecto de carga:** Si se conecta una carga $R_L$ en paralelo con $R_2$, la tensión cae a menos que $R_L \gg R_2$ (idealmente $R_L \ge 10 \cdot R_2$) o se utilice un búfer seguidor con amplificador operacional.

### Divisor de Corriente:
Para dos resistores en paralelo por los que entra una corriente total $I_{total}$:
$$I_1 = I_{total} \cdot \frac{R_2}{R_1 + R_2}, \qquad I_2 = I_{total} \cdot \frac{R_1}{R_1 + R_2}$$

## 4. Teoremas de Thévenin y Norton
Cualquier red lineal activa de dos terminales puede reducirse a un circuito equivalente simple:
* **Equivalente de Thévenin:** Una fuente de tensión ideal $V_{th}$ en serie con una resistencia $R_{th}$.
  * $V_{th}$: Tensión a circuito abierto entre terminales.
  * $R_{th}$: Resistencia equivalente vista desde los terminales apagando todas las fuentes independientes (fuentes de tensión como cortocircuitos, fuentes de corriente como circuitos abiertos).
* **Equivalente de Norton:** Una fuente de corriente ideal $I_N$ en paralelo con $R_N$ (donde $I_N = \frac{V_{th}}{R_{th}}$ y $R_N = R_{th}$).
* **Máxima Transferencia de Potencia:** Una carga $R_L$ conectada a una fuente lineal recibe la máxima potencia posible cuando su valor coincide exactamente con la resistencia interna de la fuente:
$$R_L = R_{th}$$
