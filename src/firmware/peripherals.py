"""Coordinador de sensores y actuadores opcionales del robot."""
from camera import Camera
from quadruped_motion import QuadrupedMotion
from touch_sensor import TouchSensor


class PeripheralController:
    def __init__(self, servo_pins=None, touch_pin=32, camera_enabled=False):
        self.motion = QuadrupedMotion(servo_pins)
        self.touch = TouchSensor.from_esp32(touch_pin)
        self.camera = Camera(camera_enabled)

    def poll(self):
        event = self.touch.poll()
        if event:
            self.motion.command("walk", 0.35)
        return {"touch": event, "camera": self.camera.status(), "motion": self.motion.snapshot()}

    def command(self, intent, speed=0.5):
        self.motion.command(intent, speed)

    def update(self):
        self.motion.update()

    def deinit(self):
        self.motion.command("stop")
        self.motion.deinit()
