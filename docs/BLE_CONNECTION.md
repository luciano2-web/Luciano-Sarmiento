# Conexión Bluetooth real entre la app y Félix

## Placa compatible

La app se conecta por **Bluetooth Low Energy (BLE)** al ESP32 que ejecuta el firmware MicroPython del repositorio. No usa Bluetooth clásico, HC‑05 ni el puerto serie del Arduino. El firmware anuncia la placa con el nombre **Félix** y el servicio **Nordic UART Service (NUS)**.

El servicio y sus características tienen estos identificadores:

- Servicio: `6e400001-b5a3-f393-e0a9-e50e24dcca9e`
- Recibir datos en la placa (RX): `6e400002-b5a3-f393-e0a9-e50e24dcca9e`
- Enviar notificaciones desde la placa (TX): `6e400003-b5a3-f393-e0a9-e50e24dcca9e`

## Preparar la placa

1. Usa una placa ESP32 compatible con el firmware del proyecto y conecta la pantalla y el sensor siguiendo la guía de hardware.
2. Copia el firmware de `src/firmware` a la placa, incluidos `main.py`, `bluetooth_bridge.py`, `device_session.py`, `display.py`, `touch_sensor.py` y `src/core/device_protocol.py`, además del controlador OLED necesario.
3. Reinicia la placa. En la consola debe aparecer que Félix está anunciándose y esperando conexión BLE.
4. Mantén la placa encendida y cerca de la tablet. El teléfono y la placa necesitan Bluetooth activado.

El nombre anunciado puede cambiarse mediante `BLUETOOTH_DEVICE_NAME` en `src/core/constants.py`; la búsqueda de la app encuentra nombres que contengan «Félix», «Felix» o «GatoGPT».

## Conectar desde la APK

1. Abre Félix y toca **Buscar placa**.
2. Acepta el permiso de Bluetooth del sistema. En Android antiguo se solicita ubicación porque el sistema la exige para escanear BLE.
3. Elige **Félix** en la lista de dispositivos encontrados.
4. Espera a que la app confirme el protocolo. El estado **Conectado a la placa de Félix** solo aparece después de descubrir el servicio NUS, habilitar notificaciones y recibir el mensaje `hello_ack`.
5. Toca el sensor conectado a GPIO 32. La placa envía el gesto y la app muestra la reacción de Félix.
6. Para volver a conectar, toca **Desconectar** y repite la búsqueda.

La app divide los mensajes en fragmentos BLE conservadores de 20 bytes y usa mensajes JSONL del protocolo compartido. Esta comunicación envía eventos y controles de texto; todavía no transmite voz o audio.

## Si no aparece o no conecta

- Comprueba que la placa esté encendida y que su consola muestre el anuncio de Félix.
- Comprueba que el permiso de Bluetooth esté concedido y que Bluetooth esté activado en la tablet.
- Una placa con otro nombre no aparecerá en los resultados filtrados; revisa `BLUETOOTH_DEVICE_NAME`.
- Si aparece, pero dice que no ofrece el servicio BLE de Félix, ese firmware no está ejecutando el puente NUS del repositorio.
- Si el servicio aparece, pero no llega `hello_ack`, confirma que el firmware usa la misma versión de `src/core/device_protocol.py` y que el servidor BLE está activo.
- HC‑05/HC‑06 y conexiones Bluetooth clásicas no son compatibles con este cliente.

En escritorio se puede instalar `bleak==3.0.1` y usar el cliente BLE desde Python. La APK de depuración se compila en el workflow [Android BLE debug build](../.github/workflows/android-ble-build.yml).

## Alcance comprobado y pendiente

El workflow de GitHub ha compilado la APK. Eso confirma que se produjo el paquete de depuración, pero no sustituye una instalación en una tablet ni una prueba con el ESP32 físico. La primera conexión, permisos, alcance, eventos táctiles y reconexión todavía se deben probar en el hardware.

Fuentes técnicas:
- [Backend Android de Bleak](https://bleak.readthedocs.io/en/stable/backends/android.html)
- [APIs de python-for-android](https://python-for-android.readthedocs.io/en/latest/apis.html)
