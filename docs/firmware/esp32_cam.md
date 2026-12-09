# Visión de Félix con ESP32-CAM

Félix usa dos placas. El ESP32-WROOM-32 conserva los cuatro servos, la pantalla y el sensor táctil. El ESP32-CAM AI Thinker con OV2640 envía vídeo MJPEG por Wi-Fi a la app. La cámara no comparte pines con los servos ni necesita un cable de datos hacia la placa principal.

## Preparar el módulo de cámara

1. Abre [esp32_cam.ino](../../src/firmware/esp32_cam/esp32_cam.ino) en Arduino IDE con el paquete Espressif ESP32 3.x. Selecciona **AI Thinker ESP32-CAM** y habilita PSRAM si el menú lo permite. Esta distribución de pines es específica de esa placa.
2. Copia `camera_settings.example.h` como `camera_settings.h` en la carpeta del sketch y configura la red de 2,4 GHz y un token privado de al menos 16 caracteres. El archivo de configuración real está excluido de Git.
3. Carga el sketch mediante el programador compatible con tu placa. Abre el monitor serie a 115200 y copia la URL de vídeo `http://…:82/stream`.
4. Conecta la app a la misma red privada. Mantén el puerto de la cámara dentro de esa red. El HTTP del módulo no cifra la foto ni el token. Apaga el módulo cuando no quieras que pueda capturar.

## Configuración de la app

En Windows, macOS y Linux, instala `kivy bleak websocket-client certifi` en un entorno Python y ejecuta `python main.py`. Android incluye estas dependencias en el APK de prueba. El repositorio todavía no genera una app de iOS.

Abre **Cámara en vivo** y escribe la URL del flujo y el token del ESP32-CAM. Para ver solo el vídeo local, pulsa **Conectar vídeo**. Si además escribes la clave y el identificador de un [modelo Gemini Live con entrada de vídeo](https://ai.google.dev/gemini-api/docs/live), al conectar se abre una sesión persistente y la app muestra lo que el modelo va describiendo. El chat habitual conserva su propio proveedor en el menú **API**.

La vista local recibe fotogramas continuamente. Para el modelo, el cliente toma el fotograma reciente aproximadamente una vez por segundo, dentro de la misma sesión. La latencia de las descripciones depende de la red y del proveedor. Cerrar la vista corta el envío. El vídeo enviado a Gemini puede consumir cuota y se procesa fuera de la red local.

## Comprobar las cuatro patas

Usa la [guía de la placa de movimiento](flashing.md). Las patas se mapean a delantera izquierda (GPIO13), delantera derecha (GPIO14), trasera izquierda (GPIO25) y trasera derecha (GPIO26). Empieza con el cuerpo sujeto y los recorridos revisados. Comprueba cada pata por separado antes de comprobar las parejas diagonales: delantera izquierda con trasera derecha y delantera derecha con trasera izquierda. El mapa y el sentido de giro deben corresponder al montaje real.

Solo en banco supervisado, habilita `ENABLE_MOTION` en la placa de movimiento, conecta por BLE y pulsa **Marcha IA** una vez. Pide al modelo que camine. Si devuelve la acción `walk`, el firmware ejecuta un ciclo con límite de 900 ms. Puedes desactivar la sesión desde la app o parar con un doble toque. La cámara y la ruta de imagen se prueban por separado antes de probarlas junto con las patas.

La ruta se verifica en software. Quedan pendientes la captura con el módulo físico, el enlace BLE real y la marcha con carga.

Con la placa de control conectada por BLE y la marcha desactivada, pulsa **Mostrar fotograma en OLED** para enviar una imagen monocroma reciente a la pantalla de Félix. El vídeo continuo se mantiene en la app. En escritorio instala también Pillow para este control.
