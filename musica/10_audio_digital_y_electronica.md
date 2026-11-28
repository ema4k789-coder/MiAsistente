# Audio digital y musica con electronica

## Audio digital en dos pasos
1. Muestreo: se mide la senal a intervalos regulares (frecuencia de muestreo).
2. Cuantizacion: cada medida se guarda con una cantidad fija de bits (profundidad).

## Teorema de Nyquist
Para reconstruir una senal sin error se necesita muestrear al menos al doble de la frecuencia mas alta.
- 44.1 kHz cubre hasta 22.05 kHz, por encima del limite auditivo humano (20 kHz).
- 48 kHz se usa en video; 96 kHz en produccion y masterizacion.
- Si se muestrea por debajo del doble, aparece aliasing: frecuencias falsas que no se pueden quitar despues. Se evita con un filtro antialiasing antes del convertidor.

## Bits y rango dinamico
- 16 bits dan alrededor de 96 dB de rango dinamico; suficiente para escuchar.
- 24 bits dan alrededor de 144 dB; se usan para grabar y mezclar con headroom.
- Dither: ruido minimo agregado al reducir a 16 bits para evitar distorsion de cuantizacion.

## Latencia
- Latencia total = tiempo de buffer + conversion + procesamiento.
- Buffer de 128 muestras a 48 kHz = 2.7 ms; 256 muestras = 5.3 ms; 512 muestras = 10.7 ms.
- Para tocar en vivo conviene 128 a 256 muestras; para mezclar se puede subir y liberar CPU.

## Puentes con electronica
- ESP32 y audio: I2S conecta el microcontrolador a un DAC (por ejemplo PCM5102) o a un codec. I2S lleva reloj de bit, reloj de palabra y datos.
- Frecuencias tipicas: 44.1 o 48 kHz con 16 o 24 bits.
- Un DAC externo evita el ruido del conversor interno del microcontrolador.
- MIDI por UART a 31250 baudios en DIN clasico; por USB se usa la clase MIDI estandar.
- Para sintetizar: tabla de ondas o sintesis aditiva; el limite es la RAM y la frecuencia de actualizacion.
- Un potenciometro o encoder se lee por ADC y se mapea a parametros; filtrar la lectura para evitar saltos.

## Medir y no adivinar
- Osciloscopio para ver la forma de onda y el nivel pico a pico.
- Analizador de espectro para verificar frecuencias y ruido.
- Multimetro para alimentacion y consumo del modulo.
- Nivel de salida de linea: alrededor de 1 V RMS (-10 dBV) en equipos de consumo; verificar el datasheet antes de conectar.

## Errores comunes
- Alimentar un DAC con una fuente ruidosa y culpar al convertidor.
- Muestrear a 22 kHz una senal con contenido en 15 kHz y escuchar aliasing.
- Exportar a 16 bits desde una mezcla con picos cerca de 0 dBFS sin dejar margen.
- Conectar salida de linea a entrada de microfono sin atenuador: satura.
