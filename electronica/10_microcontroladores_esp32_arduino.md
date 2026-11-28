# Microcontroladores: ESP32 y Arduino

## 1. Niveles y límites eléctricos
* ESP32: lógica de 3.3 V; las entradas NO toleran 5 V. Máximo recomendado por pin: 12 mA (absoluto 40 mA). Usar driver o transistor para cargas.
* Arduino UNO (ATmega328P): lógica de 5 V; máximo 20 mA por pin y 200 mA en total.
* Alimentar sensores de 5 V desde el ESP32 exige level shifter o divisor resistivo en las entradas del microcontrolador.
* Todos los pines necesitan masa común entre etapas.

## 2. Entradas analógicas
* ESP32: ADC de 12 bits (0 a 4095), rango útil aproximado 0 a 3.3 V con atenuación de 11 dB; lectura ruidosa, promediar varias muestras.
* Arduino UNO: ADC de 10 bits (0 a 1023) con referencia de 5 V.
* Conversión: $V = \dfrac{lectura}{máximo} \cdot V_{ref}$.

Ejemplo ESP32: lectura 2048 con referencia 3.3 V: $V = (2048/4095) \cdot 3.3 \approx 1.65\text{ V}$.

## 3. Salidas PWM
* ESP32: periférico LEDC, 16 canales, resolución configurable de 1 a 16 bits.
* Arduino: `analogWrite()` de 8 bits (0 a 255) en pines compatibles PWM.
* Duty: $D = valor / máximo$; la tensión media es $D \cdot V_{CC}$.

Ejemplo Arduino: `analogWrite(pin, 128)` da 50 % de duty.

## 4. Comunicaciones
* UART: TX/RX cruzados, 9600 a 115200 baudios, niveles 3.3 V o 5 V según placa.
* I2C: SDA y SCL con resistencias pull-up de 4.7 $k\Omega$ a 3.3 V; direcciones de 7 bits; útil para sensores y pantallas OLED.
* SPI: MOSI, MISO, SCK y CS; más rápido, ideal para memorias y displays TFT.
* No conectar dispositivos de 5 V a I2C de 3.3 V sin adaptador.

## 5. Ejemplo mínimo (Arduino)
```cpp
const int ledPin = 2;

void setup() {
  pinMode(ledPin, OUTPUT);
  Serial.begin(115200);
}

void loop() {
  digitalWrite(ledPin, HIGH);
  delay(500);
  digitalWrite(ledPin, LOW);
  delay(500);
  int lectura = analogRead(A0);
  Serial.println(lectura);
}
```

## 6. Ejemplo mínimo (ESP32 con MicroPython)
```python
from machine import Pin, PWM
import time

led = PWM(Pin(2), freq=1000)
led.duty_u16(32768)  # 50 % de 65535

while True:
  time.sleep(1)
```

## 7. Buenas prácticas
* Separar alimentación de motores y lógica; usar capacitor de 100 $\mu F$ cerca del driver.
* No alimentar motores desde el pin de 3.3 V; usar fuente externa con masa común.
* Proteger entradas con resistencia serie y diodos de recorte si llegan señales externas.
* Para medir corriente usar shunt de bajo valor y amplificador diferencial.