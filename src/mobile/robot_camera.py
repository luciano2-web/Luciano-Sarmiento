"""Capture a single JPEG from Félix's optional network camera."""
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

MAX_SNAPSHOT_BYTES = 2_000_000


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def _camera_request(url, token):
    endpoint = urlsplit(url)
    if endpoint.scheme not in ("http", "https") or not endpoint.hostname or endpoint.username is not None:
        raise ValueError("Escribe la URL HTTP o HTTPS de la cámara, sin credenciales.")
    request = Request(url)
    if token:
        request.add_unredirected_header("X-Felix-Camera-Token", token)
    return request


def fetch_snapshot(url, token=""):
    with build_opener(NoRedirects()).open(_camera_request(url, token), timeout=8) as response:
        if response.headers.get_content_type() != "image/jpeg":
            raise ValueError("La cámara debe devolver una foto JPEG, no un flujo de vídeo.")
        image = response.read(MAX_SNAPSHOT_BYTES + 1)
    if len(image) > MAX_SNAPSHOT_BYTES or not image.startswith(b"\xff\xd8") or not image.endswith(b"\xff\xd9"):
        raise ValueError("La foto de la cámara está incompleta o supera 2 MB.")
    return image


def iter_video_frames(url, token, stopped):
    """Yield JPEGs from the ESP32-CAM multipart stream on a background thread."""
    if stopped.is_set():
        return
    with build_opener(NoRedirects()).open(_camera_request(url, token), timeout=5) as response:
        boundary = response.headers.get_param("boundary")
        if response.headers.get_content_type() != "multipart/x-mixed-replace" or not boundary:
            raise ValueError("Usa la URL de vídeo /stream del ESP32-CAM.")
        delimiter = b"--" + boundary.encode("ascii")
        while not stopped.is_set():
            line = response.readline(512).rstrip(b"\r\n")
            if line != delimiter:
                raise ValueError("El vídeo de la cámara se interrumpió.")
            if response.readline(512).strip().lower() != b"content-type: image/jpeg":
                raise ValueError("Se esperaba un fotograma JPEG.")
            length = response.readline(128).strip().lower()
            if not length.startswith(b"content-length:"):
                raise ValueError("El fotograma no declara su tamaño.")
            size = int(length.split(b":", 1)[1])
            if not 0 < size <= MAX_SNAPSHOT_BYTES or response.readline(4) != b"\r\n":
                raise ValueError("Encabezado de vídeo inválido.")
            jpeg = response.read(size)
            if stopped.is_set():
                return
            if len(jpeg) != size or not jpeg.startswith(b"\xff\xd8") or not jpeg.endswith(b"\xff\xd9"):
                raise ValueError("El fotograma llegó incompleto.")
            separator = response.read(2)
            if stopped.is_set():
                return
            if separator != b"\r\n":
                raise ValueError("Separador de vídeo inválido.")
            yield jpeg
