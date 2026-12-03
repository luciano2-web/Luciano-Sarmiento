import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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
