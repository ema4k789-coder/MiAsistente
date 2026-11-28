# MIDI y DAW basico

## Que es MIDI
MIDI no es audio: son mensajes de control. Un mensaje Note On enciende una nota y Note Off la apaga. La velocidad (velocity) va de 1 a 127 y define la intensidad, no el volumen exacto.

## Mensajes habituales
- Note On / Note Off: nota (0 a 127; 60 es Do central en la convencion mas usada) y velocity.
- Control Change (CC): CC1 modulacion, CC7 volumen, CC10 paneo, CC11 expresion, CC64 sostenido del piano.
- Program Change: cambia el sonido o preset.
- Pitch bend: desvio de afinacion.
- Reloj MIDI y tempo: sincronizan arpegiadores y secuenciadores.

## Canales y conexion
- Hay 16 canales; cada uno puede llevar un instrumento distinto.
- MIDI DIN clasico: 31.25 kbaud, con conectores IN, OUT y THRU.
- USB-MIDI y MIDI por Bluetooth funcionan igual a nivel de mensajes.
- Un teclado controlador envia mensajes al DAW; el DAW los graba y los reproduce hacia un instrumento virtual.

## DAW: conceptos
- Proyecto: tempo, compas y formato de audio (44.1 o 48 kHz).
- Pistas: audio o MIDI; cada una con volumen, paneo y efectos.
- Buses: agrupan pistas para procesarlas juntas.
- Cuantizacion: alinea notas a la grilla; usar con cuidado para no perder el groove.
- Automatizacion: curvas de volumen, paneo o parametros de un plugin a lo largo del tiempo.
- Exportacion: WAV a 24 bits para mezclar; MP3 o AAC para escuchar; masterizar aparte.

## Instrumentos virtuales y plugins
- VST o AU: instrumentos y efectos que se cargan dentro del DAW.
- El plugin genera el sonido; el DAW solo lo hospeda.
- Latencia: tiempo entre tocar y escuchar. Bajar el tamano de buffer (128 o 256 muestras) reduce latencia pero exige mas CPU.

## Flujo recomendado
1. Configurar tempo y compas antes de grabar.
2. Grabar una pista guia (click y una referencia armonica).
3. Grabar por partes y comping: elegir las mejores tomas.
4. Editar: cortar silencios, ajustar tiempos, aplicar fundidos cortos.
5. Mezclar y exportar.

## Errores comunes
- Confundir velocity con volumen del fader: son cosas distintas.
- Cuantizar todo a la grilla al 100 por ciento: la musica suena mecanica.
- Grabar MIDI sin click y pelear despues con la grilla.
- Guardar el proyecto sin las carpetas de audio: aparecen pistas vacias al abrir.
