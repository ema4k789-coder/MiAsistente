# MIDI y Python: puente entre musica y programacion

Este documento conecta la musica con la programacion: como se representa una nota en
el protocolo MIDI, como leerlo con Python y que errores de tiempo aparecen al
programar secuencias.

## Formato de los mensajes MIDI

- MIDI transmite bytes. Un mensaje tipico empieza con un byte de estado y sigue con
  uno o dos bytes de datos.
- El byte de estado se divide en dos nibbles: el alto indica el tipo de mensaje y el
  bajo el canal (0 a 15). Ejemplos: 0x90 es note on en el canal 1, 0x80 es note off
  en el canal 1, 0xB0 es control change.
- Los bytes de datos van de 0 a 127 porque usan 7 bits. La velocidad (velocity)
  tambien va de 0 a 127.
- Note on con velocidad 0 equivale a note off en la practica.

## Numero de nota y frecuencia

- Cada nota tiene un numero de 0 a 127. El La4 (A4) es 69 y corresponde a 440 Hz.
- Formula de temperamento igual: f = 440 * 2^((n - 69) / 12).
- Ejemplos: Do4 = 60 (261.63 Hz); La3 = 57 (220 Hz); Do5 = 72 (523.25 Hz).

## Ejemplo minimo en Python

```python
import mido

salida = mido.open_output("Nombre del puerto MIDI")
salida.send(mido.Message("note_on", note=69, velocity=100))
salida.send(mido.Message("note_off", note=69, velocity=0))
```

Sin librerias externas, los bytes crudos son:

```python
note_on_la4 = bytes([0x90, 69, 100])
note_off_la4 = bytes([0x80, 69, 0])
```

## Tiempo y tempo

- A 120 pulsos por minuto (BPM) cada negra dura 0.5 segundos: 60 / 120.
- MIDI clock envia 24 pulsos por negra, es decir 48 pulsos por segundo a 120 BPM.
- Errores comunes al programar:
  - Usar time.sleep acumulativo: el error se suma en cada nota. Mejor calcular
    tiempos absolutos contra un reloj de referencia, como hace un metronomo.
  - Enviar note on sin note off: la nota queda sonando para siempre.
  - Confundir canales: un mensaje 0x91 suena en el canal 2, no en el 1.
- Para practicar ritmo, un metronomo visual o sonoro con acentos ayuda a marcar el
  pulso sin depender del oido al principio.
