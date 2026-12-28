"""A persistent Gemini Live session for Félix's camera."""
import base64
import json
from threading import Event, Lock
from time import monotonic
from urllib.parse import urlencode

LIVE_ENDPOINT = (
    "wss://generativelanguage.googleapis.com/ws/"
    "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
)


class VisionStop(Event):
    """Cancel new writes without waiting for a write already admitted."""

    def __init__(self):
        super().__init__()
        self.finished = Event()
        self._admission = Lock()

    def set(self):
        with self._admission:
            super().set()

    def send(self, socket, message):
        with self._admission:
            if self.is_set():
                return False
        # An admitted write can finish during cancellation. The UI also
        # takes this lock, so the actual I/O must stay outside it.
        socket.send(message)
        return True


def stream_vision(key, model, latest_frame, stopped, on_caption):
    import certifi
    from websocket import WebSocketException, WebSocketTimeoutException, create_connection

    model = model.strip().removeprefix("models/")
    if not key or not model:
        raise ValueError("Escribe la clave y el identificador del modelo Gemini Live.")

    try:
        if stopped.is_set():
            return
        socket = create_connection(LIVE_ENDPOINT + "?" + urlencode({"key": key}), timeout=8,
                                   sslopt={"ca_certs": certifi.where()})
        try:
            if not stopped.send(socket, json.dumps({"setup": {
                "model": "models/" + model,
                "generationConfig": {"responseModalities": ["AUDIO"]},
                "outputAudioTranscription": {},
                "systemInstruction": {"parts": [{"text": (
                    "Eres la visión de Félix. Describe brevemente en español lo que ves "
                    "y qué se movió. Reconoce si no puedes identificarlo."
                )}]},
            }})):
                return
            if "setupComplete" not in json.loads(socket.recv()):
                raise RuntimeError("Gemini Live no aceptó la sesión. Verifica el modelo.")
            socket.settimeout(0.2)
            previous = None
            next_frame = next_prompt = monotonic()
            caption = ""
            while not stopped.is_set():
                now = monotonic()
                frame = latest_frame()
                if frame is not None and frame is not previous and now >= next_frame:
                    if not stopped.send(socket, json.dumps({"realtimeInput": {"video": {
                        "mimeType": "image/jpeg",
                        "data": base64.b64encode(frame).decode("ascii"),
                    }}})):
                        return
                    previous, next_frame = frame, now + 1
                    if now >= next_prompt:
                        if not stopped.send(socket, json.dumps({"realtimeInput": {
                            "text": "¿Qué está cambiando en la escena? Responde con una frase corta.",
                        }})):
                            return
                        next_prompt = now + 5
                try:
                    if stopped.is_set():
                        return
                    payload = socket.recv()
                except WebSocketTimeoutException:
                    continue
                if not payload:
                    raise RuntimeError("Gemini Live cerró la conexión.")
                event = json.loads(payload)
                if "goAway" in event:
                    raise RuntimeError("La sesión de Gemini Live terminó. Vuelve a conectar.")
                content = event.get("serverContent", {})
                if content.get("interrupted") and caption:
                    caption = ""
                    on_caption("")
                fragment = content.get("outputTranscription", {}).get("text")
                if fragment:
                    caption += fragment
                    on_caption(caption)
                if content.get("turnComplete"):
                    caption = ""
        finally:
            socket.close(timeout=1)
    except (OSError, WebSocketException, ValueError) as exc:
        raise RuntimeError("No se pudo conectar con Gemini Live. Revisa la clave, el modelo y la red.") from exc
