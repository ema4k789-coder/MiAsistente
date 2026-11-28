# Diagramas y Mapas Conceptuales con Mermaid

## 1. Reglas de sintaxis validas
* Un solo bloque por respuesta y como maximo 12 nodos.
* IDs de nodo sin espacios ni acentos: R1, C1, Q1, REG.
* Etiquetas con espacios, parentesis, comas o dos puntos siempre entre comillas: R1["R1 1k"].
* Sin HTML dentro del diagrama.
* Tipos recomendados: flowchart LR o TD para circuitos y procesos, mindmap para mapas conceptuales, stateDiagram-v2 para estados, sequenceDiagram para comunicacion entre bloques.
* Los valores van en la etiqueta: C1["C 1000 uF"].

## 2. Rectificador de media onda
```mermaid
flowchart LR
    AC["AC 12 V"] --> D["Diodo 1N4007"]
    D --> VDC["+Vdc"]
    VDC --> C["C 1000 uF"]
    C --> GND["GND"]
    VDC --> LOAD["Carga"]
    LOAD --> GND
```

## 3. Puente rectificador con filtro
```mermaid
flowchart LR
    AC["AC 12 V"] --> B["Puente 4x 1N4007"]
    B --> VDC["+Vdc"]
    VDC --> C["C 1000 uF"]
    C --> GND["GND"]
    VDC --> LOAD["Carga"]
    LOAD --> GND
```

## 4. Fuente regulada con 7805
```mermaid
flowchart LR
    IN["12 V DC"] --> C1["C 0.33 uF"]
    C1 --> REG["7805"]
    REG --> OUT["5 V"]
    OUT --> C2["C 0.1 uF"]
    C2 --> LOAD["Carga"]
    REG --> GND["GND"]
    LOAD --> GND
```

## 5. LED con resistencia limitadora
```mermaid
flowchart LR
    VCC["5 V"] --> R["R 220 ohm"]
    R --> LED["LED rojo Vf 2 V"]
    LED --> GND["GND"]
```

## 6. Divisor de tension
```mermaid
flowchart LR
    VIN["Vin"] --> R1["R1"]
    R1 --> VOUT["Vout"]
    VOUT --> R2["R2"]
    R2 --> GND["GND"]
    VOUT --> LOAD["Carga"]
    LOAD --> GND
```

## 7. Transistor como interruptor con diodo volante
```mermaid
flowchart LR
    CTRL["GPIO 3.3 V"] --> RG["Rg 1k"]
    RG --> Q["MOSFET Q1"]
    VCC["12 V"] --> LOAD["Carga o motor"]
    LOAD --> Q
    Q --> GND["GND"]
    LOAD --> D["Diodo volante"]
    D --> VCC
```

## 8. Amplificador operacional inversor
```mermaid
flowchart LR
    IN["Vin"] --> RIN["Rin 1k"]
    RIN --> NEG["Entrada -"]
    NEG --> OP["Opamp"]
    OP --> OUT["Vout"]
    OUT --> RF["Rf 10k"]
    RF --> NEG
    POS["Entrada +"] --> GND["GND"]
```

## 9. Filtro RC pasabajos
```mermaid
flowchart LR
    IN["Vin"] --> R["R 1k"]
    R --> OUT["Vout"]
    OUT --> C["C 100 nF"]
    C --> GND["GND"]
    OUT --> LOAD["Carga"]
    LOAD --> GND
```

## 10. ESP32 con sensor por I2C
```mermaid
flowchart LR
    ESP["ESP32 3.3 V"] -->|SDA| SENS["Sensor I2C"]
    ESP -->|SCL| SENS
    ESP -->|3V3| SENS
    ESP -->|GND| SENS
    PULL["Pull-up 4.7k"] --> SENS
```

## 11. Mapa conceptual de una fuente
```mermaid
mindmap
  root((Fuente de alimentacion))
    Transformador
      Reduce la tension
    Rectificador
      Puente de diodos
      Caida 1.4 V
    Filtro
      Capacitor
      Rizado
    Regulacion
      7805
      LM317
```

## 12. Proceso de diseno
```mermaid
flowchart TD
    NEED["Definir salida V e I"] --> CALC["Calcular etapas"]
    CALC --> SIM["Verificar corrientes y potencia"]
    SIM --> BUILD["Armar en protoboard"]
    BUILD --> TEST["Medir tension y rizado"]
    TEST --> ADJ["Ajustar valores"]
    ADJ --> PCB["Pasar a placa"]
```

## 13. Estados de una fuente protegida
```mermaid
stateDiagram-v2
    [*] --> Apagada
    Apagada --> Encendida: interruptor
    Encendida --> Protegida: sobrecorriente
    Protegida --> Apagada: reinicio
```

## 14. Buenas practicas al pedir un diagrama
* Indicar tension de entrada, tension de salida y corriente de carga.
* Pedir un solo diagrama si el circuito es simple; separar potencia y control.
* Verificar que cada nodo tenga conexion a masa cuando corresponda.
* No mezclar en el mismo bloque un diagrama de circuito y un mapa conceptual.
