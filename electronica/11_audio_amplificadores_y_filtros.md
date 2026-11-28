# Audio: Amplificadores Operacionales y Filtros

## 1. Amplificador operacional ideal
* Ganancia en inversor: $A = -R_f / R_{in}$.
* Ganancia en no inversor: $A = 1 + R_f / R_g$.
* Impedancia de entrada muy alta, impedancia de salida muy baja, ancho de banda limitado por el producto ganancia-ancho de banda (GBW).
* La ganancia real se recorta al llegar al riel de alimentación (saturación).

Ejemplo inversor: $R_{in} = 1\,k\Omega$, $R_f = 10\,k\Omega$: $A = -10$. Una entrada de 0.2 V produce 2 V de salida con fase invertida.

## 2. Decibeles
La ganancia en decibeles es:
$$G_{dB} = 20 \log_{10}\left(\frac{V_{sal}}{V_{ent}}\right)$$
* Ganancia 10 = 20 dB; ganancia 2 = 6 dB; atenuación a la mitad = -6 dB.
* Potencia: $P_{dB} = 10 \log_{10}(P_{sal}/P_{ent})$.

## 3. Filtros RC
Filtro pasabajos de primer orden:
$$f_c = \frac{1}{2\pi R C}$$
Ejemplo: $R = 1\,k\Omega$, $C = 100\,nF$: $f_c \approx 1.59\text{ kHz}$.
* Por debajo de $f_c$ la señal pasa; por encima cae 20 dB por década.
* Pasabajos atenúa agudos y ruido; pasaaltos elimina continua y frecuencias bajas.
* Para audio se usan filtros activos Sallen-Key con operacionales y pendientes de 12 o 24 dB por octava.

## 4. Acoplamiento e impedancias
* Un capacitor en serie acopla señal y bloquea continua: elegir $C$ para que $f_c = 1/(2\pi R C)$ quede muy por debajo de la banda útil (por ejemplo 20 Hz).
* Regla de impedancias: la entrada del siguiente bloque debe ser al menos 10 veces la impedancia de salida del anterior para no atenuar.
* Línea de 600 $\Omega$ o 10 $k\Omega$ típicas en equipos de audio.

## 5. Amplificadores de potencia
* Clase A: lineal, baja distorsión, muy baja eficiencia (20 a 30 %).
* Clase AB: la más usada en audio, eficiencia 50 a 70 %, distorsión de cruce corregida con polarización.
* Clase D: conmutada, eficiencia superior al 85 %, requiere filtro de salida y buena fuente.
* Potencia en un parlante: $P = V_{rms}^2 / R$. Ejemplo: 8 $\Omega$ con 10 V rms: $P = 100/8 = 12.5\text{ W}$.
* Nunca conectar parlantes por debajo de la impedancia mínima del amplificador.

## 6. Ruido y buenas prácticas
* Alimentación desacoplada con 100 $\mu F$ y 100 nF cerca del amplificador.
* Masas separadas de señal y potencia, unidas en un solo punto.
* Cables de señal cortos y apantallados cuando hay motores o fuentes conmutadas.
* Proteger la salida contra cortocircuito y continua (capacitor de salida o relé de protección).