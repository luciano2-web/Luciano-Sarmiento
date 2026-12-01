"""Cámara opcional. No bloquea el firmware si todavía no hay cámara."""


class Camera:
    def __init__(self, enabled=False):
        self.enabled = bool(enabled)
        self.ready = False

    def initialize(self):
        # El ESP32-WROOM-32 no tiene cámara integrada; requiere placa/cableado.
        self.ready = False
        return False

    def capture(self):
        if not self.ready:
            return None
        return None

    def status(self):
        return {"enabled": self.enabled, "ready": self.ready}
