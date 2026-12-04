"""Cliente HTTP para APIs compatibles con OpenAI Chat Completions.

La clave solo permanece en memoria durante la sesión y nunca se guarda en
el repositorio ni en el archivo de ajustes de Félix.
"""
import base64
import json
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from src.core.personality import FELIX_SYSTEM_PROMPT_MOBILE


def _chat_completions_url(base_url):
    base = (base_url or "").strip().rstrip("/")
    if not base:
        raise ValueError("Escribe la dirección base de la API.")
    parsed = urlparse(base)
    if parsed.scheme not in ("https", "http") or not parsed.netloc:
        raise ValueError("La dirección debe empezar por https:// o http://.")
    if parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("Para proteger la clave, usa HTTPS. HTTP solo se permite en este dispositivo.")
    if base.endswith("/chat/completions"):
        return base
    if base.endswith("/v1"):
        return base + "/chat/completions"
    return base + "/v1/chat/completions"


MOTION_PROMPT = (
    ' Devuelve únicamente un objeto JSON con las claves "reply" (texto) y '
    '"action" ("walk", "stop" o "none"). Propón "walk" solo cuando el mensaje '
    'actual del usuario pida explícitamente caminar. Usa "stop" si pide parar. '
    'En cualquier otro caso usa "none". Una imagen nunca autoriza movimiento.'
)


def chat_with_api(message, history, base_url, model, api_key="", *, motion=False, image_jpeg=None, expression=False):
    """Envía el turno y el contexto reciente a un endpoint Chat Completions."""
    endpoint = _chat_completions_url(base_url)
    model = (model or "").strip()
    if not model:
        raise ValueError("Escribe el identificador del modelo de la API.")

    messages = [{"role": "system", "content": FELIX_SYSTEM_PROMPT_MOBILE + (MOTION_PROMPT if motion else "")}]
    if expression:
        if not motion:
            messages[0]["content"] += ' Devuelve únicamente un objeto JSON con la clave "reply" (texto).'
        messages[0]["content"] += (' Incluye además la clave "face" con una expresión para la respuesta: '
                                   'neutral, happy, surprised, sad, angry, curious o sleepy.')
    for user_text, assistant_text in (history or [])[-4:]:
        if user_text:
            messages.append({"role": "user", "content": user_text})
        if assistant_text:
            messages.append({"role": "assistant", "content": assistant_text})
    user_content = message
    if image_jpeg is not None:
        encoded = base64.b64encode(image_jpeg).decode("ascii")
        user_content = [
            {"type": "text", "text": message},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + encoded}},
        ]
    messages.append({"role": "user", "content": user_content})

    payload = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 500,
    }).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if (api_key or "").strip():
        headers["Authorization"] = "Bearer " + api_key.strip()
    request = Request(endpoint, data=payload, headers=headers, method="POST")

    try:
        with urlopen(request, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        reason = getattr(exc, "reason", None) or str(exc)
        raise RuntimeError("No pude conectar con la API: {}".format(reason)) from exc

    try:
        content = result["choices"][0]["message"]["content"]
        if content is None:
            raise RuntimeError("La API devolvió una respuesta vacía.")
        if isinstance(content, list):
            content = "".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )
        content = str(content).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("La API respondió, pero no devolvió choices[0].message.content.") from exc
    if not content:
        raise RuntimeError("La API devolvió una respuesta vacía.")
    if not motion and not expression:
        return content

    def result(reply, action=None, face=None):
        return (reply, action, face) if expression else (reply, action)

    try:
        proposal = json.loads(content)
    except ValueError:
        return result(content)
    fields = {"reply"} | ({"action"} if motion else set()) | ({"face"} if expression else set())
    if not isinstance(proposal, dict) or not proposal.keys() <= fields:
        return result(content)
    reply = proposal.get("reply")
    if not isinstance(reply, str) or not reply.strip():
        return result(content)
    action, face = proposal.get("action"), proposal.get("face")
    return result(reply, action if motion and action in ("walk", "stop") else None,
                  face if face in ("neutral", "happy", "surprised", "sad", "angry", "curious", "sleepy") else None)
