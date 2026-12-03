"""Capture a single JPEG from Félix's optional network camera."""
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

MAX_SNAPSHOT_BYTES = 2_000_000


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def fetch_snapshot(url, token=""):
    endpoint = urlsplit(url)
    if endpoint.scheme not in ("http", "https") or not endpoint.hostname or endpoint.username is not None:
        raise ValueError("Escribe la URL HTTP o HTTPS de la cámara, sin credenciales.")
    request = Request(url)
    if token:
        request.add_unredirected_header("X-Felix-Camera-Token", token)
    with build_opener(NoRedirects()).open(request, timeout=8) as response:
        if response.headers.get_content_type() != "image/jpeg":
            raise ValueError("La cámara debe devolver una foto JPEG, no un flujo de vídeo.")
        image = response.read(MAX_SNAPSHOT_BYTES + 1)
    if len(image) > MAX_SNAPSHOT_BYTES or not image.startswith(b"\xff\xd8") or not image.endswith(b"\xff\xd9"):
        raise ValueError("La foto de la cámara está incompleta o supera 2 MB.")
    return image
