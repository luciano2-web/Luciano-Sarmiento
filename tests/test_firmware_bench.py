import ast
import re
import sys
from pathlib import Path
from unittest.mock import Mock

from src.firmware.device_session import DeviceSession

ROOT = Path(__file__).resolve().parents[1]


def test_idle_faces_are_local_and_do_not_overwrite_touch_on_reset():
    bridge, display, motion = Mock(), Mock(), Mock()
    session = DeviceSession(bridge, display, motion)
    for elapsed in (29999, 30000, 31000, 119999, 120000, 121000):
        session.update_idle_face(elapsed)
    assert [call.args[0] for call in display.show_felix_face.call_args_list] == ['curious', 'sleepy']
    bridge.send.assert_not_called()
    motion.command.assert_not_called()
    session.touch('pet')
    session.update_idle_face(0)
    assert display.show_felix_face.call_args.args == ('happy',)
    session.update_idle_face(30000)
    assert display.show_felix_face.call_args.args == ('curious',)


def test_phone_acknowledgment_uses_the_existing_angry_face():
    bridge, display, motion = Mock(), Mock(), Mock()
    session = DeviceSession(bridge, display, motion)
    session.touch('annoyed')
    bridge.receive.side_effect = [
        {'type': 'emotion', 'request_id': '1', 'payload': {'name': 'angry'}}, None,
    ]
    session.poll()
    motion.command.assert_called_once_with('stop')
    assert display.show_felix_face.call_args.args == ('angry',)


def test_flat_flash_guide_covers_firmware_imports():
    guide = (ROOT / 'docs/firmware/flashing.md').read_text()
    files = dict((dest, path) for path, dest in re.findall(r'fs cp (src/\S+\.py) :(\S+)\.py', guide))
    local = {p.stem for p in (ROOT / 'src/firmware').glob('*.py')} | {'device_protocol'}
    assert 'main' in files
    for path in files.values():
        for node in ast.walk(ast.parse((ROOT / path).read_text())):
            if isinstance(node, ast.ImportFrom) and node.module in local:
                assert node.module in files, (path, node.module)


def test_walk_pulse_releases_pwm_and_cannot_be_extended(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / 'src/firmware'))
    import quadruped_motion as q

    class FakePWM:
        def __init__(self, pin, freq):
            self.duty = None
        def duty_u16(self, value):
            self.duty = value

    monkeypatch.setattr(q, 'PWM', FakePWM)
    monkeypatch.setattr(q, 'Pin', int)
    tick = [100]
    monkeypatch.setattr(q.time, 'ticks_ms', lambda: tick[0])
    motion = q.QuadrupedMotion(dict(zip(q.SERVO_NAMES, (13, 14, 25, 26))))
    assert all(s._pwm.duty == 0 for s in motion.legs.values())
    motion.command('walk')
    motion.update(101)
    assert all(s._pwm.duty > 0 for s in motion.legs.values())
    tick[0] += 800
    motion.command('walk')
    assert motion.update(999)['mode'] == 'walk'
    assert motion.update(1000)['mode'] == 'idle'
    assert all(s._pwm.duty == 0 for s in motion.legs.values())
    motion.command('walk')
    motion.update(901)
    motion.command('stop')
    assert all(s._pwm.duty == 0 for s in motion.legs.values())


def test_four_legs_move_in_diagonal_pairs(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / 'src/firmware'))
    import quadruped_motion as q

    monkeypatch.setattr(q.time, 'ticks_ms', lambda: 0)
    motion = q.QuadrupedMotion()
    motion.command('walk', 0.5)
    legs = motion.update(333)['legs']
    assert set(legs) == {'front_left', 'front_right', 'rear_left', 'rear_right'}
    assert legs['front_left']['angle'] == legs['rear_right']['angle'] > 90
    assert legs['front_right']['angle'] == legs['rear_left']['angle'] < 90
