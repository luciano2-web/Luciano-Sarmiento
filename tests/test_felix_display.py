import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace


def test_oled_faces_and_monochrome_frame(monkeypatch):
    monkeypatch.setitem(sys.modules, "machine", SimpleNamespace(I2C=None, Pin=None))
    monkeypatch.setitem(sys.modules, "ssd1306", SimpleNamespace(SSD1306_I2C=None))
    path = Path(__file__).resolve().parents[1] / "src" / "firmware" / "display.py"
    spec = importlib.util.spec_from_file_location("test_firmware_display", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    class FakeOLED:
        def __init__(self):
            self.buffer = bytearray(1024)
            self.calls = []

        def __getattr__(self, name):
            return lambda *args: self.calls.append((name, args))

    display = module.DisplayController()
    display.oled = FakeOLED()
    display.is_initialized = True
    drawings = set()
    for face in ("neutral", "happy", "surprised", "sad", "angry", "curious", "sleepy"):
        display.oled.calls.clear()
        assert display.show_felix_face(face)
        drawings.add(tuple(display.oled.calls))
    assert len(drawings) == 7

    display.oled.calls.clear()
    assert not display.show_bitmap(bytes(1023))
    assert not display.show_bitmap("0" * 1024)
    assert display.oled.calls == []
    bitmap = bytes(range(256)) * 4
    assert display.show_bitmap(bitmap)
    assert display.oled.buffer == bitmap
    assert display.oled.calls == [("show", ())]
