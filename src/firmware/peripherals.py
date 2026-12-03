"""Coordinador de sensores y actuadores opcionales del robot."""
from camera import Camera
from quadruped_motion import QuadrupedMotion



class PeripheralController:
    def __init__(self, servo_pins=None, camera_enabled=False):
        self.motion = QuadrupedMotion(servo_pins)

        self.camera = Camera(camera_enabled)


    def command(self, intent, speed=0.5):
        self.motion.command(intent, speed)

    def update(self):
        self.motion.update()

    def deinit(self):
        self.motion.command("stop")
        self.motion.deinit()
