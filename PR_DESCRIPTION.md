# Firmware: cuatro patas y periféricos opcionales

## Cambios

- Un servo por pata: `front_left`, `front_right`, `rear_left`, `rear_right`.
- Marcha diagonal coordinada y límites de 15° a 165°.
- TouchPad GPIO32 con evento `pet` sin bloquear el firmware.
- Interfaz de cámara opcional: informa `ready=false` hasta seleccionar una placa/cámara compatible.
- `PeripheralController` centraliza touch, cámara y movimiento.
- `remotion.py` permite simular la marcha sin hardware.

## Verificación

Ejecutar `python remotion.py` para la simulación de terminal o gráfica.

## Hardware pendiente

Antes de energizar: confirmar GPIO, fuente externa de 5 V para servos y tierra común.
La cámara no debe anunciarse como funcional hasta seleccionar una placa ESP32-S3 o módulo compatible.
