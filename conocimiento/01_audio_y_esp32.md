# Audio digital y ESP32: puente entre electronica y musica

Este documento conecta la electronica con la musica: como un microcontrolador ESP32
genera y reproduce audio, y que limites fisicos aparecen al pasar del mundo analogico
al digital.

## Teorema de muestreo

- Para digitalizar una senal hay que muestrear al menos al doble de la frecuencia mas
  alta que se quiere conservar (teorema de Nyquist).
- Con una frecuencia de muestreo de 44100 Hz se conservan componentes hasta 22050 Hz,
  que cubre el rango audible humano tipico (20 Hz a 20 kHz).
- Con 8000 Hz solo se conservan sonidos hasta 4000 Hz: sirve para voz telefonica, no
  para musica con platillos.
- Si se muestrea por debajo del doble de la frecuencia aparece aliasing: una senal
  aguda se convierte en una frecuencia falsa mas grave.

## Resolucion y rango dinamico

- Cada muestra se guarda con una cantidad fija de bits. Con 16 bits hay 65536 niveles.
- El rango dinamico teorico de una senal de 16 bits es aproximadamente 98 dB
  (6.02 dB por bit mas 1.76 dB); con 8 bits baja a unos 50 dB y se escucha el ruido
  de cuantizacion.
- Para musica se usa 16 bits o 24 bits; para avisos simples alcanza con 8 bits.

## Salidas de audio del ESP32

- El ESP32 clasico tiene dos convertidores digital-analogico internos de 8 bits en
  GPIO25 y GPIO26. Sirven para tonos y avisos, no para musica de calidad.
- Para audio de 16 bits estereo se usa un periferico I2S con DMA hacia un DAC externo,
  por ejemplo un PCM5102. El ESP32 tiene dos perifericos I2S (I2S0 e I2S1).
- I2S transmite tres lineas tipicas: reloj de bit (BCLK), reloj de palabra (WS/LRCK)
  y datos (SD). El DAC externo reconstruye la senal analogica y se conecta a un
  amplificador.

## Generar un tono con PWM

Para una nota simple alcanza con PWM (ledc en Arduino). Ejemplo para La4 = 440 Hz:

```cpp
ledcSetup(0, 440, 10);      // canal 0, 440 Hz, 10 bits de resolucion
ledcAttachPin(25, 0);       // GPIO25 al canal 0
ledcWriteTone(0, 440);      // emite 440 Hz
ledcWriteTone(0, 0);        // silencio
```

La frecuencia de la nota se calcula con la formula de temperamento igual:
f = 440 * 2^((n - 69) / 12), donde n es el numero MIDI de la nota.

## Cuidados de conexion

- Un parlante de 8 ohm no se conecta directo al pin: hace falta un amplificador
  (por ejemplo PAM8403) o un transistor con resistencia de base.
- La alimentacion del amplificador debe compartir masa con el ESP32, y conviene
  separar la alimentacion del ruido digital con capacitores de desacople cerca
  del integrado.
- La corriente pico del parlante puede reiniciar el ESP32 si la fuente es debil:
  usar fuente de al menos 1 A para amplificadores pequenos.
