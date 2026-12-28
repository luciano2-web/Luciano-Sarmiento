import json
import sys
from email.message import Message
from io import BytesIO
from threading import Event, Thread
from types import SimpleNamespace
from unittest.mock import patch

from src.mobile import live_vision
from src.mobile.live_vision import stream_vision
from src.mobile.robot_camera import iter_video_frames


def test_cancelled_video_reader_does_not_open_camera():
    stop = Event()
    stop.set()
    with patch("src.mobile.robot_camera.build_opener") as opener:
        assert list(iter_video_frames("http://camera.invalid/stream", "", stop)) == []
        opener.assert_not_called()


def test_video_reader_discards_frame_when_stopped_during_body_read():
    stop = Event()
    frame = b"\xff\xd8test\xff\xd9"

    class Response(BytesIO):
        def read(self, size):
            data = super().read(size)
            if size == len(frame):
                stop.set()
            return data

    response = Response(b"--felixframe\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(frame)
                        + frame + b"\r\n")
    response.headers = Message()
    response.headers["Content-Type"] = "multipart/x-mixed-replace; boundary=felixframe"
    with patch("src.mobile.robot_camera.build_opener") as opener:
        opener.return_value.open.return_value = response
        assert list(iter_video_frames("http://camera.invalid/stream", "", stop)) == []
    assert stop.is_set() and response.closed


def test_video_parses_successive_jpeg_frames():
    frames = [b"\xff\xd8first\xff\xd9", b"\xff\xd8second\xff\xd9"]
    response = BytesIO(b"".join(
        b"--felixframe\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(frame)
        + frame + b"\r\n" for frame in frames
    ))
    response.headers = Message()
    response.headers["Content-Type"] = "multipart/x-mixed-replace; boundary=felixframe"
    with patch("src.mobile.robot_camera.build_opener") as opener:
        opener.return_value.open.return_value = response
        stop = Event()
        stream = iter_video_frames("http://192.168.1.2:82/stream", "token", stop)
        assert [next(stream), next(stream)] == frames
        stop.set()
        assert list(stream) == []
        assert response.closed


def test_live_vision_sends_video_and_receives_caption_on_one_socket():
    stop = getattr(live_vision, "VisionStop", Event)()
    sent, captions = [], []
    frame = b"\xff\xd8test\xff\xd9"

    def receive():
        if len(sent) == 1:
            return '{"setupComplete":{}}'
        stop.set()
        return '{"serverContent":{"outputTranscription":{"text":"Se movió la cola."},"turnComplete":true}}'

    socket = SimpleNamespace(send=lambda data: sent.append(json.loads(data)), recv=receive,
                             settimeout=lambda _: None, close=lambda **_: None)
    modules = {
        "certifi": SimpleNamespace(where=lambda: "ca.pem"),
        "websocket": SimpleNamespace(WebSocketException=ConnectionError,
                                     WebSocketTimeoutException=TimeoutError,
                                     create_connection=lambda *_, **__: socket),
    }
    with patch.dict(sys.modules, modules):
        stream_vision("token", "test-model", lambda: frame, stop, captions.append)

    assert sent[0]["setup"]["model"] == "models/test-model"
    assert sent[1]["realtimeInput"]["video"]["data"] == "/9h0ZXN0/9k="
    assert captions == ["Se movió la cola."]


def test_interruption_clears_only_an_unfinished_caption():
    stop = live_vision.VisionStop()
    captions = []
    events = iter([
        {"setupComplete": {}},
        {"serverContent": {"outputTranscription": {"text": "Completa"}, "turnComplete": True}},
        {"serverContent": {"interrupted": True}},
        {"serverContent": {"outputTranscription": {"text": "Incompleta"}}},
        {"serverContent": {"interrupted": True}},
        {"serverContent": {"outputTranscription": {"text": "Nueva"}, "turnComplete": True}},
    ])

    def receive():
        event = next(events)
        if event.get("serverContent", {}).get("outputTranscription", {}).get("text") == "Nueva":
            stop.set()
        return json.dumps(event)

    socket = SimpleNamespace(send=lambda _: None, recv=receive,
                             settimeout=lambda _: None, close=lambda **_: None)
    modules = {
        "certifi": SimpleNamespace(where=lambda: "ca.pem"),
        "websocket": SimpleNamespace(WebSocketException=ConnectionError,
                                     WebSocketTimeoutException=TimeoutError,
                                     create_connection=lambda *_, **__: socket),
    }
    with patch.dict(sys.modules, modules):
        stream_vision("token", "test-model", lambda: None, stop, captions.append)
    assert captions == ["Completa", "Incompleta", "", "Nueva"]


def test_pause_after_frame_encoding_refuses_new_video_and_prompt(monkeypatch):
    stop = getattr(live_vision, "VisionStop", Event)()
    sent, closed = [], []
    dumps = json.dumps

    def serialize(message):
        encoded = dumps(message)
        if "video" in message.get("realtimeInput", {}):
            stop.set()
        return encoded

    socket = SimpleNamespace(send=lambda data: sent.append(json.loads(data)),
                             recv=lambda: '{"setupComplete":{}}',
                             settimeout=lambda _: None, close=lambda **_: closed.append(True))
    monkeypatch.setattr(live_vision.json, "dumps", serialize)
    with patch.dict(sys.modules, _socket_modules(socket)):
        stream_vision("token", "model", lambda: b"fake jpeg", stop, lambda _: None)
    assert stop.is_set() and closed == [True]
    assert [list(message) for message in sent] == [["setup"]]


def _socket_modules(socket):
    return {
        "certifi": SimpleNamespace(where=lambda: "ca.pem"),
        "websocket": SimpleNamespace(WebSocketException=ConnectionError,
                                     WebSocketTimeoutException=TimeoutError,
                                     create_connection=lambda *_, **__: socket),
    }


def test_pause_does_not_wait_for_admitted_write_and_blocks_followup():
    stop = live_vision.VisionStop()
    writing, release, confirmed = Event(), Event(), Event()
    sent = []

    def send(message):
        sent.append(message)
        writing.set()
        assert release.wait(3)

    socket = SimpleNamespace(send=send)

    def pause():
        stop.set()
        confirmed.set()

    writer = Thread(target=stop.send, args=(socket, "video"), daemon=True)
    pauser = Thread(target=pause, daemon=True)
    writer.start()
    try:
        assert writing.wait(3)
        pauser.start()
        assert confirmed.wait(1)
        assert stop.is_set() and writer.is_alive()
        assert not stop.send(socket, "prompt")
    finally:
        release.set()
        writer.join(3)
        if pauser.ident is not None:
            pauser.join(3)
    assert not writer.is_alive() and not pauser.is_alive()
    assert confirmed.is_set() and stop.is_set()
    assert not stop.send(socket, "prompt")
    assert sent == ["video"]


def test_interruption_clears_only_an_unfinished_caption():
    stop = live_vision.VisionStop()
    captions = []
    events = iter([
        {"setupComplete": {}},
        {"serverContent": {"outputTranscription": {"text": "Completa"}, "turnComplete": True}},
        {"serverContent": {"interrupted": True}},
        {"serverContent": {"outputTranscription": {"text": "Incompleta"}}},
        {"serverContent": {"interrupted": True}},
        {"serverContent": {"outputTranscription": {"text": "Nueva"}, "turnComplete": True}},
    ])

    def receive():
        event = next(events)
        if event.get("serverContent", {}).get("outputTranscription", {}).get("text") == "Nueva":
            stop.set()
        return json.dumps(event)

    socket = SimpleNamespace(send=lambda _: None, recv=receive,
                             settimeout=lambda _: None, close=lambda **_: None)
    modules = {
        "certifi": SimpleNamespace(where=lambda: "ca.pem"),
        "websocket": SimpleNamespace(WebSocketException=ConnectionError,
                                     WebSocketTimeoutException=TimeoutError,
                                     create_connection=lambda *_, **__: socket),
    }
    with patch.dict(sys.modules, modules):
        stream_vision("token", "test-model", lambda: None, stop, captions.append)
    assert captions == ["Completa", "Incompleta", "", "Nueva"]
