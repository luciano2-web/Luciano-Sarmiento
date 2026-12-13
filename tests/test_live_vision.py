import json
import sys
from email.message import Message
from io import BytesIO
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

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
    stop = Event()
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
    stop = Event()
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
