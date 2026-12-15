# Hardware connections

Based on the project setup:

| Signal | STM32F411CEU6 connection |
|---|---|
| Piezo sensor analog output (S) | PA0 / ADC1_IN0 |
| Piezo sensor VCC (+) | 3.3 V |
| Piezo sensor GND (-) | GND |
| USART2 TX | PA2 (AF7) to USB-TTL adapter RX |
| USB-TTL GND | Common GND with STM32 |

The Python dashboard currently defaults to `COM6` at `115200` baud. Change `PORT` in `Python_Dashboard/dashboard.py` to the COM port assigned on your computer.

Verify the wiring and voltage levels for your particular sensor/module and USB-TTL adapter before powering the circuit.
