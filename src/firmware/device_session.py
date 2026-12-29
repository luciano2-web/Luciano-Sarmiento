"""Nonblocking application routing for the BLE bridge (MicroPython compatible)."""


class DeviceSession:
    def __init__(self, bridge, display, motion=None):
        self.bridge = bridge
        self.display = display
        self.motion = motion
        self.counter = 0
        self.pending = []
        self.motion_epoch = 0
        self.motion_armed = False
        self._idle_face = None

    def update_idle_face(self, elapsed_ms):
        # Offline expression only: never sends motion commands.
        if elapsed_ms >= 120000:
            face = 'sleepy'
        elif elapsed_ms >= 30000:
            face = 'curious'
        else:
            face = None
        if face != self._idle_face:
            self._idle_face = face
            if face is not None:
                self.display.show_felix_face(face)

    def touch(self, gesture):
        if gesture not in ('pet', 'annoyed'):
            return
        if gesture == "annoyed":
            self.stop_motion()
        self.counter += 1
        request_id = str(self.counter)
        # Local feedback remains available when no phone is connected.
        self.display.show_felix_face('happy' if gesture == 'pet' else 'surprised')
        if self.bridge.send({'type': 'touch_event', 'payload': {'gesture': gesture}, 'request_id': request_id}):
            self.pending.append(request_id)
            self.pending = self.pending[-16:]

    def stop_motion(self):
        if self.motion is None:
            return
        self.motion_armed = False
        self.motion_epoch += 1
        self.motion.command('stop')
        self.bridge.send({'type': 'diagnostic', 'payload': {'motion_epoch': self.motion_epoch}})

    def poll(self):
        if not self.bridge.is_connected():
            self.pending = []
        # Bound work per iteration so a busy phone cannot starve the touch sensor.
        for _ in range(8):
            message = self.bridge.receive()
            if message is None:
                break
            kind = message['type']
            request_id = message.get('request_id')
            if kind in ('hello', 'ping'):
                self.bridge.send({'type': 'hello_ack' if kind == 'hello' else 'pong',
                                  'payload': {'motion': True, 'motion_epoch': self.motion_epoch}
                                  if kind == 'hello' and self.motion else {},
                                  'request_id': request_id})
            elif kind == 'motion' and self.motion:
                payload = message.get('payload', {})
                action = payload.get('action')
                if action == 'stop':
                    self.stop_motion()
                elif self.bridge.is_connected() and payload.get('epoch') == self.motion_epoch:
                    if action == 'arm':
                        self.motion_armed = True
                    elif action == 'walk' and self.motion_armed:
                        self.motion.command('walk', 0.5)
            elif kind == 'face':
                name = message.get('payload', {}).get('name')
                if name in ('neutral', 'happy', 'surprised', 'sad', 'angry', 'curious', 'sleepy'):
                    self.display.show_felix_face(name)
            elif kind == 'bitmap' and not self.motion_armed and hasattr(self.display, 'show_bitmap'):
                from binascii import a2b_base64

                data = message.get('payload', {}).get('data')
                if isinstance(data, str) and len(data) == 1368:
                    try:
                        self.display.show_bitmap(a2b_base64(data))
                    except (TypeError, ValueError):
                        pass
            elif kind == 'emotion' and request_id in self.pending:
                name = message.get('payload', {}).get('name')
                if name in ('happy', 'angry'):
                    self.pending.remove(request_id)
                    self.display.show_felix_face(name)
