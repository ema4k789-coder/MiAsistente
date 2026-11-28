# Diodos Prácticos: LEDs, Recortadores, Sujetadores y Zener

## 1. Diodo LED y resistencia limitadora
El LED es un diodo que emite luz cuando conduce. Su tensión umbral depende del color:
* Rojo: $V_f \approx 1.8\text{ a }2.1\text{ V}$.
* Verde y amarillo: $V_f \approx 2.0\text{ a }2.2\text{ V}$.
* Azul y blanco: $V_f \approx 3.0\text{ a }3.3\text{ V}$.
* Infrarrojo: $V_f \approx 1.2\text{ V}$.

La corriente se limita SIEMPRE con una resistencia en serie. Como el diodo tiene tensión propia, no se usa $I = V/R$:
$$I = \frac{V_{fuente} - V_f}{R} \qquad R = \frac{V_{fuente} - V_f}{I}$$

Ejemplo: LED rojo ($V_f = 2\text{ V}$), fuente de 5 V, $R = 220\,\Omega$:
* $I = (5 - 2) / 220 = 3 / 220 \approx 13.6\text{ mA}$.
* Potencia del LED: $P_{LED} = V_f \cdot I = 2 \cdot 0.0136 \approx 27\text{ mW}$ (no se calcula con $I^2R$).
* Potencia de la resistencia: $P_R = I^2 \cdot R = 0.0136^2 \cdot 220 \approx 41\text{ mW}$.
* Potencia total entregada: $5 \cdot 0.0136 \approx 68\text{ mW}$.

Corriente típica de un LED indicador: 10 a 20 mA. Nunca se conecta directo a la fuente (se destruye). La curva V-I es exponencial: pequeños cambios de tensión producen grandes cambios de corriente.

## 2. Recortador (limiter / clipper)
Circuito con diodos que LIMITA los picos de una señal a un valor máximo o mínimo, sin desplazar el nivel medio. Se arma con un diodo y una fuente de referencia, en derivación (paralelo a la señal) o en serie.
* Recorte superior: diodo con cátodo a $+V_{ref}$. La salida no supera $V_{ref} + V_f$.
* Recorte inferior: diodo con ánodo a $-V_{ref}$. La salida no baja de $-V_{ref} - V_f$.
* Recorte de dos niveles: dos ramas, una para cada pico.

Ejemplo: señal senoidal de $\pm 5\text{ V}$, referencia superior $+2\text{ V}$ con diodo de silicio: la salida queda recortada en $+2.7\text{ V}$ (pico plano). Con otra rama a $-2\text{ V}$ queda entre $-2.7\text{ V}$ y $+2.7\text{ V}$.

Usos: proteger entradas de ADC y amplificadores operacionales, dar forma de onda, eliminar picos de ruido.

## 3. Sujetador (clamp / restaurador de nivel DC)
Circuito con un capacitor en serie y un diodo a una referencia que DESPLAZA el nivel DC de la señal completa, sin recortar su forma.
* El capacitor se carga al valor de referencia y suma o resta ese valor a toda la onda.
* Ejemplo: onda cuadrada de $\pm 5\text{ V}$, capacitor en serie y diodo a tierra con el cátodo hacia arriba: la salida queda entre 0 y $+10\text{ V}$ (sube 5 V).
* Con el diodo invertido (clamp negativo): la salida queda entre $-10$ y $0\text{ V}$ (baja 5 V).

Diferencia clave: el recortador elimina parte de la señal; el sujetador conserva la forma y solo mueve su nivel. Usos: restauración de nivel en video, protección de comparadores, acoplamiento de señales.

## 4. Diodo volante o de rueda libre (flyback)
Se conecta en antiparalelo con cargas inductivas (relés, motores, bobinas). Al cortar la corriente, la inductancia genera un pico $V = -L\,di/dt$ que puede destruir el transistor. El diodo ofrece un camino de descarga y recicla ese pico.
* Relés y motores lentos: 1N4007.
* PWM de alta frecuencia: diodo Schottky o de recuperación rápida.

## 5. Regulación con diodo Zener
El Zener trabaja en ruptura inversa manteniendo $V_Z$ constante. La resistencia serie limita la corriente:
$$R_s = \frac{V_{in} - V_Z}{I_Z + I_L}$$

Ejemplo: $V_{in} = 12\text{ V}$, Zener 1N4733 ($V_Z = 5.1\text{ V}$), carga $I_L = 20\text{ mA}$, corriente mínima del Zener $I_Z = 5\text{ mA}$:
* $R_s = (12 - 5.1) / (0.020 + 0.005) = 6.9 / 0.025 = 276\,\Omega$; valor comercial: $270\,\Omega$.
* Potencia en la resistencia: $P_R = I^2 R = 0.025^2 \cdot 270 \approx 0.17\text{ W}$ (usar 0.5 W).
* Potencia en el Zener: $P_Z = V_Z \cdot I_Z \approx 5.1 \cdot 0.005 \approx 26\text{ mW}$ (1N4733 admite 1 W).

El Zener es un regulador elemental en derivación: sirve para cargas pequeñas y constantes. Con cargas variables conviene un regulador 78xx o LM317.

## 6. Rectificadores y PIV
* Media onda: un diodo, PIV aproximada $V_{pico}$ de la entrada.
* Onda completa en puente: cuatro diodos, PIV aproximada $V_{pico}$ por diodo, caída total $2V_f \approx 1.4\text{ V}$.
* La frecuencia de rizado del puente es el doble de la red (100 Hz con 50 Hz).