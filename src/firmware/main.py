"""Arranque local de Félix: copiar como /main.py a un ESP32 clásico."""
import time

from display import DisplayController
from touch_sensor import TouchSensor
from bluetooth_bridge import BluetoothBridge
from device_session import DeviceSession
from peripherals import PeripheralController

# Enable only for a supervised, supported bench test.
ENABLE_MOTION = False
SERVO_PINS = {"front_left": 13, "front_right": 14, "rear_left": 25, "rear_right": 26}

def main():
    display = DisplayController()
    if not display.initialize():
        print("[Felix] Revisa OLED, controlador y conexiones I2C.")
        return
    bridge = BluetoothBridge()
    # Un servo por pata. Confirmar GPIO y fuente externa antes de energizar.
    peripherals = None
    try:
        peripherals = PeripheralController(SERVO_PINS if ENABLE_MOTION else None)
        bridge.start_server()
        session = DeviceSession(bridge, display, peripherals if ENABLE_MOTION else None)
        if not display.show_felix_face("neutral"):
            return
        print("[Felix] Calibrando. Mantén el electrodo libre.")
        sensor = TouchSensor.from_esp32()
        was_connected = bridge.is_connected()
        last_tick = time.ticks_ms()
        idle_ms = 0
        print("[Felix] Listo. Toca y suelta el electrodo.")
        while True:
            connected = bridge.is_connected()
            now = time.ticks_ms()
            idle_ms = min(120000, idle_ms + time.ticks_diff(now, last_tick))
            last_tick = now
            lost_link = was_connected and not connected
            if lost_link:
                session.stop_motion()
            if connected or lost_link:
                idle_ms = 0
            was_connected = connected
            event = sensor.poll()
            if event:
                gesture = event["type"]
                if gesture in ("pet", "annoyed"):
                    session.touch(gesture)
                    idle_ms = 0
            session.update_idle_face(idle_ms)
            session.poll()
            peripherals.update()
            time.sleep_ms(20)
    finally:
        if peripherals is not None:
            peripherals.deinit()
        bridge.close()
        display.deinitialize()


if __name__ == "__main__":
    main()
