"""Exercise the app's camera callbacks without Kivy, hardware, or the network."""
import sys
from threading import Event, Thread
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest

from src.mobile import live_vision, main, robot_camera


class Widget:
    def __init__(self, **props):
        self.disabled = False
        self.text = ""
        self.texture = None
        self.children = []
        self.handlers = {}
        self.__dict__.update(props)

    def add_widget(self, widget):
        self.children.append(widget)

    def bind(self, **handlers):
        self.handlers.update(handlers)

    def open(self):
        self.is_open = True

    def dismiss(self):
        self.is_open = False
        self.handlers["on_dismiss"](self)

    def release(self):
        if not self.disabled:
            self.handlers["on_release"](self)


@pytest.fixture
def camera(monkeypatch):
    popups, workers, callbacks, intervals = [], [], [], []

    def popup(**props):
        widget = Widget(**props)
        popups.append(widget)
        return widget

    def schedule_interval(callback, _seconds):
        event = SimpleNamespace(callback=callback, cancel=Mock())
        intervals.append(event)
        return event

    def flush():
        while callbacks:
            callbacks.pop(0)(0)

    # Workers run on demand, modeling any ordering without sleeps.
    monkeypatch.setattr(main, "Thread", lambda target, daemon: SimpleNamespace(
        start=lambda: workers.append(target)))
    monkeypatch.setattr(main, "Clock", SimpleNamespace(
        schedule_interval=schedule_interval,
        schedule_once=lambda callback, *_: callbacks.append(callback)), raising=False)
    for name in ("BoxLayout", "TextInput", "Button", "Label"):
        monkeypatch.setattr(main, name, Widget, raising=False)
    monkeypatch.setattr(main, "Popup", popup, raising=False)
    monkeypatch.setattr(main, "dp", lambda number: number, raising=False)
    for name, attr, value in (
        ("kivy.core.image", "Image", lambda source, **_: SimpleNamespace(texture=source.read())),
        ("kivy.uix.image", "Image", Widget),
    ):
        module = ModuleType(name)
        setattr(module, attr, value)
        monkeypatch.setitem(sys.modules, name, module)

    # Use the app's real methods without constructing the Kivy App or device link.
    frames = Mock(side_effect=AssertionError("Unexpected camera worker"))
    vision = Mock(side_effect=AssertionError("Unexpected Gemini worker"))
    monkeypatch.setattr(robot_camera, "iter_video_frames", frames)
    monkeypatch.setattr(live_vision, "stream_vision", vision)
    cls = main.FelixMobileApp
    app = SimpleNamespace(video_stop=Event(), _stop_camera=None, _camera_vision=None, _stopped=False,
                          api_key="configured", device_link=Mock(), disarm_motion=Mock())
    app.open_camera = cls.open_robot_camera.__get__(app)
    app.pause = cls.on_pause.__get__(app)
    app.stop = cls.on_stop.__get__(app)
    app.open_camera()
    address, token, model, key, connect, status, observation, preview, oled = popups[0].content.children
    address.text = "http://camera.invalid:82/stream"
    token.text = "dummy-token"
    return SimpleNamespace(app=app, popups=popups, workers=workers, intervals=intervals, flush=flush,
                           address=address, token=token, model=model, key=key, connect=connect,
                           status=status, observation=observation, preview=preview,
                           frames=frames, vision=vision)


def test_pause_stops_both_workers_and_reconnects_with_fresh_state(camera):
    c = camera
    c.model.text, c.key.text = "test-model", "test-key"
    streams, vision_sessions = [], []

    def read_frames(url, token, stopped):
        streams.append((url, token, stopped))
        if len(streams) == 2:
            yield b"new frame"
            c.intervals[-1].callback(0)
            assert c.preview.texture == b"new frame"
            assert c.status.text == "Vídeo en vivo"
            return
        yield b"first frame"
        c.intervals[-1].callback(0)
        assert c.preview.texture == b"first frame"
        assert c.status.text == "Vídeo en vivo"
        # Run the old vision worker and hold its callback until after reconnection.
        c.workers[1]()
        assert c.app.pause() is True
        assert stopped.is_set() and vision_sessions[0][0] is stopped
        assert c.popups[0].is_open and not c.connect.disabled
        c.intervals[0].cancel.assert_called_once()
        assert c.preview.texture is None and c.observation.text == ""
        assert c.status.text != "Vídeo en vivo"
        c.connect.release()
        c.intervals[0].callback(0)
        c.intervals[-1].callback(0)
        assert c.preview.texture is None
        c.workers[3]()
        assert vision_sessions[1][0] is not stopped
        assert not vision_sessions[1][0].is_set() and vision_sessions[1][1] is None
        # A final old frame or error racing with pause must not affect the new UI.
        yield b"late frame"
        raise OSError("old camera error")

    def vision(_key, _model, latest, stopped, caption):
        vision_sessions.append((stopped, latest()))
        if len(vision_sessions) == 1:
            caption("late caption")

    c.frames.side_effect = read_frames
    c.vision.side_effect = vision
    c.connect.release()
    c.workers[0]()
    c.flush()
    assert c.status.text == "Conectando al ESP32-CAM…"
    assert c.observation.text == "Conectando el modelo en vivo…"
    assert c.connect.disabled
    c.workers[2]()
    assert [stream[:2] for stream in streams] == [(c.address.text, c.token.text)] * 2
    assert streams[1][2] is vision_sessions[1][0]
    c.flush()


@pytest.mark.parametrize("interrupted", [False, True], ids=["eof", "error"])
def test_camera_termination_enables_retry(camera, interrupted):
    c = camera
    sessions = []

    def read_frames(_url, _token, stopped):
        sessions.append(stopped)
        if len(sessions) == 1 and interrupted:
            raise OSError("camera offline")
        return iter(())

    c.frames.side_effect = read_frames
    c.connect.release()
    c.workers[0]()
    c.flush()
    assert sessions[0].is_set()
    c.intervals[0].cancel.assert_called_once()
    assert not c.connect.disabled
    assert "Vídeo interrumpido" in c.status.text
    if interrupted:
        assert "camera offline" in c.status.text
    c.connect.release()
    c.workers[1]()
    assert sessions[1] is not sessions[0]


@pytest.mark.parametrize("stop_app", [False, True], ids=["dismiss", "on_stop"])
def test_closing_cancels_refresh_and_prevents_pending_workers_starting(camera, stop_app):
    c = camera
    c.model.text, c.key.text = "test-model", "test-key"
    c.frames.side_effect = lambda *_: iter(())
    c.vision.side_effect = None
    c.connect.release()
    if stop_app:
        c.app.stop()
        assert c.app._stopped and c.app.api_key == ""
        c.app.device_link.close.assert_called_once()
    else:
        c.popups[0].dismiss()
    c.workers[0]()
    c.workers[1]()
    c.flush()
    c.frames.assert_not_called()
    c.vision.assert_not_called()
    assert not c.popups[0].is_open
    c.intervals[0].cancel.assert_called_once()
    c.connect.release()
    assert len(c.workers) == 2
    c.app.open_camera()
    assert len(c.popups) == (1 if stop_app else 2)


@pytest.mark.parametrize("dismiss", [False, True], ids=["pause", "dismiss"])
def test_ui_returns_before_write_drains_without_reconnecting(camera, dismiss):
    c = camera
    c.model.text, c.key.text = "test-model", "test-key"
    writing, release, ui_returned = Event(), Event(), Event()
    sessions, sent = [], []

    def send(message):
        sent.append(message)
        writing.set()
        assert release.wait(4)

    def vision(_key, _model, _latest, stopped, caption):
        sessions.append(stopped)
        socket = SimpleNamespace(send=send)
        stopped.send(socket, "video")
        stopped.send(socket, "prompt")
        caption("late caption")

    c.vision.side_effect = vision
    c.connect.release()
    c.preview.texture = b"old frame"
    c.observation.text = "old caption"

    def stop_ui():
        if dismiss:
            c.popups[0].dismiss()
        else:
            c.app.pause()
        ui_returned.set()

    worker = Thread(target=c.workers[1], daemon=True)
    ui = Thread(target=stop_ui, daemon=True)
    worker.start()
    try:
        assert writing.wait(2)
        ui.start()
        assert ui_returned.wait(1), "UI waited for the retained write"
        assert worker.is_alive() and sessions[0].is_set()
        assert c.preview.texture is None and not c.observation.text
        assert c.connect.disabled and c.status.text == "Pausando vídeo…"
        c.connect.release()
        c.app.open_camera()
        assert len(c.workers) == 2 and len(c.popups) == 1
    finally:
        release.set()
        worker.join(4)
        if ui.ident is not None:
            ui.join(4)
    assert not worker.is_alive() and not ui.is_alive()
    c.flush()
    assert sent == ["video"] and not c.observation.text
    assert len(c.workers) == 2
    if dismiss:
        c.app.open_camera()
        assert len(c.popups) == 2
    else:
        assert not c.connect.disabled and c.status.text.startswith("Vídeo pausado.")
        c.connect.release()
        assert len(c.workers) == 4
