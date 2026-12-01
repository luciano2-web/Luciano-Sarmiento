"""Control de cuatro servos: una pata por servo."""
import math
import time

try:
    from machine import Pin, PWM
except ImportError:
    Pin = PWM = None

if not hasattr(time, "ticks_ms"):
    time.ticks_ms = lambda: int(time.time() * 1000)
    time.ticks_diff = lambda a, b: a - b

SERVO_NAMES = ("front_left", "front_right", "rear_left", "rear_right")
WALK_LIMIT_MS = 900


class Servo:
    def __init__(self, pin=None, minimum=15, maximum=165, neutral=90):
        self.minimum, self.maximum, self.angle = minimum, maximum, neutral
        self._pwm = None
        if PWM is not None and pin is not None:
            self._pwm = PWM(Pin(pin), freq=50)
            self.release()

    def release(self):
        if self._pwm is not None:
            self._pwm.duty_u16(0)

    def write(self, angle):
        self.angle = max(self.minimum, min(self.maximum, int(angle)))
        if self._pwm is not None:
            duty = int(1638 + (self.angle / 180.0) * 6553)
            self._pwm.duty_u16(duty)

    def deinit(self):
        if self._pwm is not None:
            self._pwm.deinit()


class QuadrupedMotion:
    """Un servo para cada pata: delantera/trasera izquierda/derecha."""
    def __init__(self, pins=None, step_hz=1.5):
        pins = pins or {name: (None, None) for name in SERVO_NAMES}
        self.legs = {name: Servo(pins[name][0] if isinstance(pins[name], (tuple, list)) else pins[name]) for name in SERVO_NAMES}
        self.step_hz, self.mode, self.speed = step_hz, "idle", 0.0
        self.started_at = time.ticks_ms()

    def pose(self, name="stand"):
        angle = {"stand": 90, "sit": 125, "rest": 145}.get(name, 90)
        for servo in self.legs.values():
            servo.write(angle)
        self.mode, self.speed = "idle", 0.0

    def command(self, intent, speed=0.5):
        if intent in ("stop", "idle"):
            self.mode, self.speed = "idle", 0.0
            for servo in self.legs.values():
                servo.release()
        elif intent in ("walk", "forward"):
            if self.mode == "walk":
                return
            self.started_at = time.ticks_ms()
            self.mode, self.speed = "walk", max(0.1, min(1.0, float(speed)))
        elif intent in ("sit", "rest"):
            self.pose(intent)

    def update(self, now=None):
        if self.mode != "walk":
            return self.snapshot()
        elapsed_ms = time.ticks_diff(time.ticks_ms() if now is None else now, self.started_at)
        if elapsed_ms >= WALK_LIMIT_MS:
            self.command("stop")
            return self.snapshot()
        elapsed = elapsed_ms / 1000.0
        phase = elapsed * self.step_hz * self.speed
        for index, name in enumerate(SERVO_NAMES):
            swing = math.sin((phase + (0.5 if index in (1, 2) else 0.0)) * 2 * math.pi)
            lift = max(0.0, swing)
            servo = self.legs[name]
            servo.write(90 + swing * (22 if lift else 12))
        return self.snapshot()

    def snapshot(self):
        return {"mode": self.mode, "speed": self.speed, "legs": {
            n: {"angle": servo.angle} for n, servo in self.legs.items()
        }}

    def deinit(self):
        for servo in self.legs.values():
            servo.deinit()
