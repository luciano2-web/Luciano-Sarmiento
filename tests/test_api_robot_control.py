import json
from email.message import Message
from io import BytesIO
from unittest.mock import patch

from src.core.device_protocol import decode_message, encode_message
from src.firmware.device_session import DeviceSession
from src.mobile.api_client import chat_with_api
from src.mobile.robot_camera import fetch_snapshot
from tests.test_device_link import Bridge, Display


def test_api_actions_are_opt_in_and_vision_uses_one_jpeg():
    reply = '{"reply":"Voy a caminar","action":"walk"}'
    response = {"choices": [{"message": {"content": reply}}]}
    jpeg = b"\xff\xd8test\xff\xd9"

    def respond(request, timeout):
        return BytesIO(json.dumps(response).encode())

    with patch("src.mobile.api_client.urlopen", side_effect=respond) as send:
        assert chat_with_api("Camina", [], "https://api.example", "custom", motion=True) == (
            "Voy a caminar", "walk",
        )
        assert chat_with_api("¿Qué ves?", [], "https://api.example", "vision", image_jpeg=jpeg) == reply
        payload = json.loads(send.call_args.args[0].data)
        content = payload["messages"][-1]["content"]
        assert payload["model"] == "vision"
        assert content[1]["image_url"]["url"] == "data:image/jpeg;base64,/9h0ZXN0/9k="
        assert '"action"' not in payload["messages"][0]["content"]


def test_camera_authentication_header_is_separate_from_api():
    jpeg = b"\xff\xd8test\xff\xd9"
    response = BytesIO(jpeg)
    response.headers = Message()
    response.headers["Content-Type"] = "image/jpeg"
    with patch("src.mobile.robot_camera.build_opener") as opener:
        opener.return_value.open.return_value = response
        assert fetch_snapshot("http://192.168.1.20:81/capture", "private-camera-token") == jpeg
        request = opener.return_value.open.call_args.args[0]
        assert request.get_header("X-felix-camera-token") == "private-camera-token"
        assert not request.has_header("Authorization")


def test_firmware_accepts_only_supported_actions_when_enabled():
    class Motion:
        def __init__(self):
            self.commands = []

        def command(self, *args):
            self.commands.append(args)

    bridge, display, motion = Bridge(), Display(), Motion()
    with_motion = DeviceSession(bridge, display, motion)
    bridge.inbox.append(decode_message(encode_message("hello", {}, "test")))
    with_motion.poll()
    assert bridge.sent[-1]["payload"] == {"motion": True, "motion_epoch": 0}

    def queue(epoch, *actions):
        bridge.inbox.extend(decode_message(encode_message("motion", {"action": action, "epoch": epoch}))
                            for action in actions)

    queue(0, "spin", "walk", "arm", "walk")
    with_motion.poll()
    assert motion.commands == [("walk", 0.5)]

    with_motion.touch("annoyed")
    queue(0, "arm", "walk")
    queue(1, "walk")
    with_motion.poll()
    assert motion.commands == [("walk", 0.5), ("stop",)]

    queue(1, "arm", "walk", "stop", "walk")
    with_motion.poll()
    assert motion.commands == [("walk", 0.5), ("stop",), ("walk", 0.5), ("stop",)]
    queue(1, "arm", "walk")
    with_motion.poll()
    assert motion.commands[-1] == ("stop",)

    queue(2, "arm", "walk")
    DeviceSession(bridge, display).poll()
    assert motion.commands[-1] == ("stop",)
