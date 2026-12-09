# Debug APK de desarrollo para probar Kivy y BLE. No incluye IA local ni generación de imágenes.
# Usar: buildozer android debug

[app]
title = GatoGPT Félix · BLE de prueba
package.name = gato_gpt_felix
package.domain = org.luciano
icon.filename = ../../assets/felix_mark.png

source.dir = ../..
source.include_exts = py,png,jpg,kv,atlas,yaml
# La raíz del repositorio también contiene scripts de Colab con sintaxis IPython.
# Excluirlos y no empaquetar firmware, demos, scripts ni pruebas en la APK móvil.
source.exclude_dirs = tests,scripts,src/scripts,src/firmware
source.exclude_patterns = gatogpt_felix_luciano_colab.py,gatogpt_felix_colab.py,gatogpt_felix_mobile.py

version = 1.0.0

requirements = python3,kivy,bleak,pyjnius,async_to_sync,async-timeout,websocket-client,certifi,pillow

orientation = portrait
fullscreen = 0
android.permissions = BLUETOOTH,BLUETOOTH_ADMIN,BLUETOOTH_SCAN,BLUETOOTH_CONNECT,ACCESS_FINE_LOCATION,INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,CAMERA
android.api = 31
android.minapi = 21
android.accept_sdk_license = True
p4a.branch = develop
p4a.commit = da1e1b20f801f0ab3712d2c0f8c6647e136d9ccb
p4a.local_recipes = recipes

[buildozer]
log_level = 2
warn_on_root = 1
