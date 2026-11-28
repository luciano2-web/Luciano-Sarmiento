# Debug APK de desarrollo para probar Kivy y BLE. No incluye IA local ni generación de imágenes.
# Usar: buildozer android debug

[app]
title = GatoGPT Félix · BLE de prueba
package.name = gato_gpt_felix
package.domain = org.luciano

source.dir = ../..
source.include_exts = py,png,jpg,kv,atlas,yaml

version = 1.0.0

requirements = python3,kivy,bleak,pyjnius,async_to_sync,async-timeout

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
