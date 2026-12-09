"""Interactive CPython bench for the real Félix gesture and motion logic."""
import json
from collections import deque

from src.core.device_protocol import decode_message, encode_message
from src.core.touch import touch_reply
from src.firmware.device_session import DeviceSession
from src.firmware.quadruped_motion import QuadrupedMotion
from src.firmware.touch_sensor import TouchSensor


class VirtualHardware:
    def __init__(self):
        self.raw = 1000
        self.face = "neutral"
        self.inbox = deque()
        self.connected = True

    def read(self):
        return self.raw

    def show_felix_face(self, face):
        self.face = face

    def is_connected(self):
        return self.connected

    def receive(self):
        return decode_message(self.inbox.popleft()) if self.inbox else None

    def send(self, message):
        if not self.connected:
            return False
        raw = encode_message(message["type"], message["payload"], message.get("request_id"))
        print("ESP32 → app:", raw.decode().strip())
        if message["type"] == "touch_event":
            self.inbox.append(touch_reply(raw))
        return True


def main():
    hardware = VirtualHardware()
    motion = QuadrupedMotion()
    sensor = TouchSensor(hardware, threshold=800)
    session = DeviceSession(hardware, hardware, motion)
    print("Comandos: tocar, soltar, esperar (ms), armar, caminar, parar, desconectar, salir")
    now = 0
    while True:
        try:
            action, *args = input("Félix > ").lower().split()
            if action == "salir":
                return
            if action in ("tocar", "soltar"):
                hardware.raw = 500 if action == "tocar" else 1000
            elif action == "esperar":
                duration = int(args[0])
                if duration < 0:
                    raise ValueError()
                now += duration
            elif action == "desconectar":
                hardware.connected = False
                hardware.inbox.clear()
                session.stop_motion()
            elif action in ("armar", "caminar", "parar") and hardware.connected:
                command = {"armar": "arm", "caminar": "walk", "parar": "stop"}[action]
                hardware.inbox.append(encode_message(
                    "motion", {"action": command, "epoch": session.motion_epoch},
                ))
            else:
                print("Comando no disponible.")
                continue
        except (ValueError, IndexError):
            print("Escribe un comando, por ejemplo: esperar 100")
            continue
        except (EOFError, KeyboardInterrupt):
            return
        event = sensor.poll(now)
        if event:
            print("Sensor:", event["type"])
            session.touch(event["type"])
        was_idle = motion.mode == "idle"
        session.poll()
        if was_idle and motion.mode == "walk":
            motion.started_at = now
        snapshot = motion.update(now)
        print(json.dumps({"cara": hardware.face, "armado": session.motion_armed, **snapshot},
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
