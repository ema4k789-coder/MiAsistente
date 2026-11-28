# Grabacion y mezcla basica

## Cadena de grabacion
Fuente (voz o instrumento) -> microfono o linea -> preamplificador o interfaz -> convertidor analogico-digital -> computadora. Cada etapa agrega ruido si se sube demasiado.

## Niveles digitales
- El maximo digital es 0 dBFS; pasarse produce distorsion dura (clipping).
- Dejar headroom: picos entre -12 y -6 dBFS durante la grabacion.
- Nivel promedio de una mezcla lista para streaming: alrededor de -14 LUFS integrados.
- Monitorear con volumen moderado; el exceso de volumen empareja todo y engaña al oido.

## Conversores y formato
- Frecuencia de muestreo: 44.1 kHz para musica, 48 kHz para video.
- Profundidad: 24 bits al grabar; 16 bits al exportar.
- Grabar en 24 bits permite bajar el nivel sin perder calidad.

## Microfonos y toma
- Dinamico (tipo SM57): robusto, para amplificadores y percusion.
- Condensador: mas sensible, para voz y ambiente; requiere alimentacion phantom.
- Regla de los 3 a 1: separar microfonos al menos tres veces la distancia de la fuente para evitar cancelaciones.
- Colocar el microfono fuera del eje para reducir sibilancia y golpes de aire.

## Mezcla: orden de trabajo
1. Limpiar: quitar ruido de fondo y respiraciones molestas.
2. Balance de volumen: faders primero con todos los canales al mismo nivel de partida.
3. Paneo: dejar el centro para voz, bajo y bombo; abrir guitarras y teclados a izquierda y derecha.
4. Ecualizacion: cortar antes que realzar. Quitar graves turbios en guitarras y voz; no realzar mas de 3 dB sin motivo.
5. Compresion: reduce la diferencia entre lo fuerte y lo suave. Valores de partida: ratio 2:1 a 4:1, threshold hasta 6 dB de reduccion de ganancia.
6. Reverb y delay: espacios cortos para cercania; largos para ambiente. Usar envios, no insertos, para controlar el nivel del efecto.
7. Automatizacion: mover niveles en partes especificas en vez de comprimir todo.

## Buses y grupos
- Agrupar bateria, guitarras, coros y efectos en buses.
- Procesar el bus entero mantiene cohesion y ahorra CPU.
- El bus master lleva el limitador final; dejar que la reduccion no supere 1 a 2 dB en picos.

## Errores comunes
- Grabar saturado y bajar despues: la distorsion no se recupera.
- Ecualizar de mas: cada realce en un instrumento quita espacio a otro.
- Comparar la mezcla solo en auriculares: probar en parlante y en telefono.
- Exportar sin revisar fase: un bajo y un bombo fuera de fase pierden graves.
