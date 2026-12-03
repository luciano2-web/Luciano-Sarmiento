# Visión de Félix con ESP32-CAM

Félix usa dos placas. El ESP32-WROOM-32 conserva los cuatro servos, la pantalla y el sensor táctil. El ESP32-CAM AI Thinker con OV2640 proporciona una foto JPEG por Wi-Fi a la app. La cámara no comparte pines con los servos ni necesita un cable de datos hacia la placa principal.

## Preparar el módulo de cámara

1. Abre [esp32_cam.ino](../../src/firmware/esp32_cam/esp32_cam.ino) en Arduino IDE con el paquete Espressif ESP32 3.x. Selecciona **AI Thinker ESP32-CAM** y habilita PSRAM si el menú lo permite. Esta distribución de pines es específica de esa placa.
2. Copia `camera_settings.example.h` como `camera_settings.h` en la carpeta del sketch y configura la red de 2,4 GHz y un token privado de al menos 16 caracteres. El archivo de configuración real está excluido de Git.
3. Carga el sketch mediante el programador compatible con tu placa. Abre el monitor serie a 115200 y copia la URL `http://…:81/capture`.
4. Conecta la app a la misma red privada. Mantén el puerto de la cámara dentro de esa red. El HTTP del módulo no cifra la foto ni el token. Apaga el módulo cuando no quieras que pueda capturar.

## Configuración de la app

En Windows y macOS, instala `kivy` y `bleak` en un entorno Python y ejecuta `python main.py` desde la raíz. Android usa la misma interfaz desde su APK. En **API**, indica la URL de tu proveedor compatible con Chat Completions, su identificador de modelo y su clave si la requiere. En un teléfono también puedes usar un servidor compatible que se ejecute en el mismo dispositivo. Para visión, selecciona un modelo multimodal compatible con `image_url` y JPEG en data URL, por ejemplo una variante Qwen VL si el servidor la ofrece. Verifica que el identificador sea el que publica tu proveedor.

En **Cámara ESP32-CAM**, escribe la URL y el token de la cámara. Escribe tu pregunta y pulsa **Capturar y enviar a la API**. Se toma una sola foto y se envía al proveedor configurado. El historial guarda la pregunta y la respuesta como texto.

## Comprobar las cuatro patas

Usa la [guía de la placa de movimiento](flashing.md). Las patas se mapean a delantera izquierda (GPIO13), delantera derecha (GPIO14), trasera izquierda (GPIO25) y trasera derecha (GPIO26). Empieza con el cuerpo sujeto y los recorridos revisados. Comprueba cada pata por separado antes de comprobar las parejas diagonales: delantera izquierda con trasera derecha y delantera derecha con trasera izquierda. El mapa y el sentido de giro deben corresponder al montaje real.

Solo en banco supervisado, habilita `ENABLE_MOTION` en la placa de movimiento, conecta por BLE y pulsa **Marcha IA** una vez. Pide al modelo que camine. Si devuelve la acción `walk`, el firmware ejecuta un ciclo con límite de 900 ms. Puedes desactivar la sesión desde la app o parar con un doble toque. La cámara y la ruta de imagen se prueban por separado antes de probarlas junto con las patas.

La ruta se verifica en software. Quedan pendientes la captura con el módulo físico, el enlace BLE real y la marcha con carga.
