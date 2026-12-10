# -*- coding: utf-8 -*-
"""
🐱 GatoGPT Félix - Versión Mobile para Snapdragon 8 Gen2
App principal que integra todos los módulos

Requisitos:
- Python 3.9+
- Kivy 2.2+
- Transformers 4.30+
- ONNX Runtime (para inferencia rápida)

Uso:
    python main.py
"""

import re
from functools import partial
from io import BytesIO
from threading import Event, Thread
from time import monotonic
from datetime import datetime
from pathlib import Path

# Importar módulos
from itertools import count

from src.core.device_protocol import decode_message, encode_message
from src.core.touch import touch_reply
from src.mobile.chat_engine import ChatEngine
from src.mobile.chat_history import PersistentChatHistory

# Importar constantes
try:
    from src.core.constants import (
        GATIMAGE_COMMAND,
        CLEAR_COMMAND,
        QUIT_COMMAND,
        HELP_COMMAND,
        FELIX_WELCOME_MESSAGE,
        FELIX_GOODBYE_MESSAGE,
        FELIX_UNKNOWN_COMMAND_MESSAGE,
    )
except ImportError:
    # Fallback si no se encuentran las constantes
    GATIMAGE_COMMAND = "@gatimage"
    CLEAR_COMMAND = "clear"
    QUIT_COMMAND = "quit"
    HELP_COMMAND = "@help"
    FELIX_WELCOME_MESSAGE = "¡Miauuu! 🐱 Hola humano, soy el Gato Félix, tu amigo felino."
    FELIX_GOODBYE_MESSAGE = "¡Hasta luego, Luciano! Ronronea... 🐱"
    FELIX_UNKNOWN_COMMAND_MESSAGE = "Miau... no conozco ese comando. Prueba con @gatimage o @help. 🐱"

# Configuración de directorios
APP_DIR = Path(__file__).parent
FELIX_MARK = str(APP_DIR.parents[1] / "assets" / "felix_mark.png")
OUTPUT_DIR = APP_DIR / "felix_outputs"
MODEL_CACHE_DIR = APP_DIR / "felix_models"
OUTPUT_DIR.mkdir(exist_ok=True)
MODEL_CACHE_DIR.mkdir(exist_ok=True)


# =============================================================================
# INTERFAZ KIVY (MÓVIL)
# =============================================================================

try:
    from kivy.clock import Clock
    from kivy.app import App
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.textinput import TextInput
    from kivy.uix.button import Button
    from kivy.uix.label import Label
    from kivy.uix.image import Image
    from kivy.uix.popup import Popup
    from kivy.storage.jsonstore import JsonStore
    from kivy.metrics import dp
    from kivy.graphics import Color, RoundedRectangle
    from kivy.uix.widget import Widget
    from kivy.core.window import Window
    KIVY_AVAILABLE = True
except ImportError:
    KIVY_AVAILABLE = False
    print("⚠️ Kivy no instalado. Instalación: pip install kivy python-for-android")


# Paleta de colores de Félix
COLORS = {
    "background": (0.075, 0.105, 0.095, 1),
    "panel": (0.13, 0.18, 0.16, 1),
    "bubble": (0.11, 0.15, 0.14, 1),
    "user": (0.20, 0.28, 0.24, 1),
    "accent": (0.29, 0.46, 0.38, 1),
    "text": (0.96, 0.92, 0.85, 1),
    "muted": (0.70, 0.74, 0.67, 1),
    "error": (1.0, 0.45, 0.42, 1),
}

class FelixMobileApp(PersistentChatHistory, App if KIVY_AVAILABLE else object):
    """Interfaz móvil de Félix con chat, BLE y ajustes de IA."""

    def __init__(self, **kwargs):
        if not KIVY_AVAILABLE:
            raise RuntimeError("Kivy no está disponible; usa FelixConsole para el modo consola.")
        super().__init__(**kwargs)
        self.chat_engine = ChatEngine()
        self.image_engine = None
        self.init_history(Path(self.user_data_dir) / "chat_history.json")
        self._generation = 0
        self.touch_ids = count(1)
        self._stopped = False
        self._busy = False
        self.api_base_url = "https://api.openai.com/v1"
        self.api_model = ""
        self.api_key = ""
        self.use_api = False
        self.motion_session = None
        self.idle_motion = False
        self._idle_event = None
        self._idle_request = None
        self._stop_camera = None
        self._camera_vision = None
        self.icon = FELIX_MARK
        self.settings_store = JsonStore(str(Path(self.user_data_dir) / "felix_settings.json"))
        if self.settings_store.exists("ai"):
            saved = self.settings_store.get("ai")
            self.api_base_url = saved.get("base_url", self.api_base_url)
            self.api_model = saved.get("model", "")
            self.use_api = bool(saved.get("use_api", False))

    def build(self):
        """Construye una conversación oscura, legible y adaptada a móvil."""
        Window.clearcolor = COLORS["background"]
        root = BoxLayout(orientation="vertical", padding=(dp(12), dp(8)), spacing=dp(7))
        with root.canvas.before:
            Color(*COLORS["background"])
            root._bg = RoundedRectangle(pos=root.pos, size=root.size, radius=[dp(18)])
        root.bind(pos=lambda w, p: setattr(w._bg, "pos", p),
                  size=lambda w, s: setattr(w._bg, "size", s))

        header = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(62),
                           spacing=dp(10), padding=(dp(2), dp(3)))
        avatar = Image(source=FELIX_MARK, size_hint_x=None, width=dp(50))
        titles = BoxLayout(orientation="vertical", spacing=0)
        title = Label(text="[b]Félix[/b]", markup=True, font_size="20sp",
                      color=COLORS["text"], halign="left", valign="bottom")
        title.bind(size=lambda label, size: setattr(label, "text_size", size))
        subtitle = Label(text="Tu compañero felino de estudio", font_size="12sp",
                         color=COLORS["muted"], halign="left", valign="top")
        subtitle.bind(size=lambda label, size: setattr(label, "text_size", size))
        titles.add_widget(title)
        titles.add_widget(subtitle)
        self.provider_chip = Button(
            text=self._provider_label(), size_hint_x=None, width=dp(76),
            background_normal="", background_color=COLORS["panel"],
            color=COLORS["text"], font_size="11sp"
        )
        self.provider_chip.bind(on_release=self.open_ai_settings)
        header.add_widget(avatar)
        header.add_widget(titles)
        header.add_widget(self.provider_chip)
        root.add_widget(header)

        from src.mobile.ble_panel import install_ble_panel
        self.device_link = install_ble_panel(self, root)
        self.touch_face = Label(text="Félix te espera 😸", size_hint_y=None, height=dp(24),
                                color=COLORS["muted"], font_size="12sp")
        root.add_widget(self.touch_face)
        controls = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.motion_button = Button(text="Marcha IA: apagada", background_normal="",
                                    background_color=COLORS["panel"], color=COLORS["text"])
        self.motion_button.bind(on_release=self.toggle_motion)
        vision = Button(text="Cámara en vivo", background_normal="",
                        background_color=COLORS["panel"], color=COLORS["text"])
        vision.bind(on_release=self.open_robot_camera)
        controls.add_widget(self.motion_button)
        controls.add_widget(vision)
        self.idle_button = Button(text="Iniciativa: no", disabled=True, background_normal="",
                                  background_color=COLORS["panel"], color=COLORS["text"])
        self.idle_button.bind(on_release=self.toggle_idle_motion)
        controls.add_widget(self.idle_button)
        root.add_widget(controls)

        self.chat_scroll = ScrollView(do_scroll_x=False, bar_width=dp(3))
        self.chat_box = GridLayout(cols=1, spacing=dp(10), size_hint_y=None,
                                   padding=(dp(3), dp(8)))
        self.chat_box.bind(minimum_height=self.chat_box.setter("height"))
        self.chat_scroll.add_widget(self.chat_box)
        root.add_widget(self.chat_scroll)

        suggestions = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(7))
        for caption, question in (("¿Qué puedes hacer?", "Félix, ¿qué puedes hacer?"),
                                  ("Ayúdame a estudiar", "Félix, ayúdame a estudiar")):
            chip = Button(text=caption, background_normal="",
                          background_color=COLORS["panel"], color=COLORS["text"],
                          font_size="11sp")
            chip.bind(on_release=lambda _btn, text=question: self.quick_ask(text))
            suggestions.add_widget(chip)
        root.add_widget(suggestions)

        compose = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(8),
                            padding=(dp(3), dp(2)))
        self.text_input = TextInput(
            hint_text="Escribe a Félix…", multiline=False, size_hint_x=1,
            background_normal="", background_active="", background_color=COLORS["panel"],
            foreground_color=COLORS["text"], hint_text_color=COLORS["muted"],
            cursor_color=COLORS["accent"], padding=(dp(14), dp(17)),
            font_size="15sp"
        )
        self.text_input.bind(on_text_validate=self.send_message)
        self.send_btn = Button(text="➤", size_hint_x=None, width=dp(54),
                               background_normal="", background_color=COLORS["accent"],
                               color=(1, 1, 1, 1), font_size="22sp")
        self.send_btn.bind(on_release=self.send_message)
        compose.add_widget(self.text_input)
        compose.add_widget(self.send_btn)
        root.add_widget(compose)

        footer = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(7))
        for caption, callback in (("@help", self.on_help_cmd),
                                  ("@gatimage", self.on_image_cmd),
                                  ("Nuevo chat", self.clear_chat)):
            button = Button(text=caption, background_normal="",
                            background_color=COLORS["panel"], color=COLORS["muted"],
                            font_size="11sp")
            button.bind(on_release=callback)
            footer.add_widget(button)
        root.add_widget(footer)

        self.add_chat_bubble(
            "¡Hola, Luciano! Soy Félix 😸 Puedo acompañarte con tus tareas, ideas, idiomas y proyectos. "
            "En API puedes elegir el modelo que usaremos.", "felix"
        )
        for message, response in self.chat_history:
            self.add_chat_bubble(message, "user")
            self.add_chat_bubble(response, "felix")
        if self.history_error:
            self.add_chat_bubble(self.history_error, "error")
        return root

    def _provider_label(self):
        if self.use_api:
            return "API · activa"
        return "API"

    def _refresh_provider_label(self):
        if hasattr(self, "provider_chip"):
            self.provider_chip.text = self._provider_label()

    def quick_ask(self, message):
        self.text_input.text = message
        self.send_message(None)

    @staticmethod
    def _open_external_url(url):
        try:
            from kivy.utils import platform
            if platform == "android":
                from jnius import autoclass
                activity = autoclass("org.kivy.android.PythonActivity").mActivity
                intent = autoclass("android.content.Intent")
                uri = autoclass("android.net.Uri").parse(url)
                activity.startActivity(intent(intent.ACTION_VIEW, uri))
                return
        except Exception:
            pass
        import webbrowser
        webbrowser.open(url)

    def open_ai_settings(self, *_):
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(14))
        scroll = ScrollView(do_scroll_x=False)
        form = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        form.bind(minimum_height=form.setter("height"))

        title = Label(text="[b]API de Félix[/b]", markup=True, size_hint_y=None,
                      height=dp(34), color=COLORS["text"], font_size="19sp",
                      halign="left")
        title.bind(size=lambda label, size: setattr(label, "text_size", size))
        form.add_widget(title)
        intro = Label(
            text="Conecta una API Chat Completions. La clave se queda solo en memoria durante esta sesión.",
            size_hint_y=None, height=dp(50), color=COLORS["muted"],
            font_size="12sp", halign="left", valign="middle"
        )
        intro.bind(size=lambda label, size: setattr(label, "text_size", size))
        form.add_widget(intro)

        def field(label_text, value, hint, password=False):
            caption = Label(text=label_text, size_hint_y=None, height=dp(23),
                            color=COLORS["text"], font_size="13sp", halign="left")
            caption.bind(size=lambda label, size: setattr(label, "text_size", size))
            form.add_widget(caption)
            entry = TextInput(text=value, hint_text=hint, multiline=False,
                              password=password, size_hint_y=None, height=dp(46),
                              background_normal="", background_active="",
                              background_color=COLORS["panel"],
                              foreground_color=COLORS["text"],
                              hint_text_color=COLORS["muted"],
                              cursor_color=COLORS["accent"],
                              padding=(dp(12), dp(13)), font_size="13sp")
            form.add_widget(entry)
            return entry

        base_input = field("Dirección base", self.api_base_url,
                           "https://servidor.example/v1 o http://127.0.0.1:puerto/v1")
        model_input = field("Modelo", self.api_model, "Identificador que exige el servidor")
        key_input = field("Clave API (opcional para MNN local)", self.api_key,
                          "Se borra al cerrar Félix", password=True)

        form.add_widget(Label(text="[b]Modelos según la documentación[/b]", markup=True,
                              size_hint_y=None, height=dp(30), color=COLORS["text"],
                              halign="left"))
        model_note = Label(
            text="Qwen3‑1.7B‑MNN se usa con MNN Chat en Android. Descarga el modelo allí; "
                 "Félix se conecta a su servidor local. El Qwen3‑0.6B del Colab original "
                 "no viene dentro de esta APK ni se ejecuta directamente aquí.",
            size_hint_y=None, height=dp(96), color=COLORS["muted"],
            font_size="12sp", halign="left", valign="middle"
        )
        model_note.bind(size=lambda label, size: setattr(label, "text_size", (size[0], None)))
        model_note.bind(texture_size=lambda label, size: setattr(label, "height", max(dp(72), size[1] + dp(8))))
        form.add_widget(model_note)

        mnn_button = Button(text="Abrir descarga: Qwen3‑1.7B‑MNN",
                            size_hint_y=None, height=dp(44), background_normal="",
                            background_color=COLORS["accent"], color=(1, 1, 1, 1),
                            font_size="12sp")
        mnn_button.bind(on_release=lambda *_: self._open_external_url(
            "https://huggingface.co/taobao-mnn/Qwen3-1.7B-MNN"))
        form.add_widget(mnn_button)
        original_button = Button(text="Ver modelo del código original: Qwen3‑0.6B",
                                 size_hint_y=None, height=dp(42), background_normal="",
                                 background_color=COLORS["panel"], color=COLORS["text"],
                                 font_size="12sp")
        original_button.bind(on_release=lambda *_: self._open_external_url(
            "https://huggingface.co/Qwen/Qwen3-0.6B"))
        form.add_widget(original_button)
        scroll.add_widget(form)
        content.add_widget(scroll)

        actions = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        use_api = Button(text="Usar API / servidor local",
                         background_normal="", background_color=COLORS["accent"],
                         color=(1, 1, 1, 1), font_size="12sp")
        local = Button(text="IA de computadora",
                       background_normal="", background_color=COLORS["panel"],
                       color=COLORS["text"], font_size="12sp")
        actions.add_widget(use_api)
        actions.add_widget(local)
        content.add_widget(actions)
        popup = Popup(title="API", content=content, size_hint=(0.94, 0.9),
                      separator_color=COLORS["accent"], background_color=COLORS["background"])

        def select_api(*_):
            base = base_input.text.strip()
            model = model_input.text.strip()
            if not base or not model:
                self.add_chat_bubble("Félix: escribe la dirección y el identificador del modelo.", "error")
                return
            self.disarm_motion()
            self.api_base_url, self.api_model = base, model
            self.api_key = key_input.text.strip()
            self.use_api = True
            self.settings_store.put("ai", base_url=base, model=model, use_api=True)
            self._refresh_provider_label()
            self.add_chat_bubble(
                "Conexión configurada. La clave no se guarda en el dispositivo; vuelve a escribirla al abrir Félix.",
                "felix"
            )
            popup.dismiss()

        def select_local(*_):
            self.disarm_motion()
            self.use_api = False
            self.api_key = ""
            self.settings_store.put("ai", base_url=base_input.text.strip(),
                                    model=model_input.text.strip(), use_api=False)
            self._refresh_provider_label()
            popup.dismiss()

        use_api.bind(on_release=select_api)
        local.bind(on_release=select_local)
        popup.open()

    def show_touch(self, gesture):
        request_id = str(next(self.touch_ids))
        event = encode_message("touch_event", {"gesture": gesture}, request_id)
        reply = decode_message(touch_reply(event))
        if reply["request_id"] == request_id and reply["type"] == "emotion":
            faces = {"happy": "😸 Félix está contento", "angry": "😾 Félix se sorprendió"}
            self.touch_face.text = faces.get(reply["payload"]["name"], "Félix te espera 😸")

    def send_message(self, instance=None):
        """Envía un mensaje al motor local o al servidor configurado."""
        message = self.text_input.text.strip()
        if not message or self._busy:
            return
        self.note_caregiver_activity()
        self.add_chat_bubble(message, "user")
        self.text_input.text = ""

        if message.lower().startswith(GATIMAGE_COMMAND):
            self.process_image_command(message)
        elif message.lower().startswith(HELP_COMMAND):
            self.process_help_command()
        elif message.lower() == CLEAR_COMMAND:
            self.clear_chat(None)
        elif message.lower() == QUIT_COMMAND:
            self.stop()
        elif self.use_api:
            self.send_api_turn(message)
        else:
            from kivy.utils import platform
            if platform == "android":
                self.add_chat_bubble(
                    "Esta APK todavía no incluye un modelo local ejecutable. En ⚙︎ descarga/activa "
                    "Qwen3‑1.7B‑MNN en MNN Chat y conecta su API local, o configura un proveedor compatible.",
                    "error"
                )
                return
            history = list(self.chat_history)
            self._start_work(message, partial(self.chat_engine.chat, message, history))

    def disarm_motion(self, notify_plate=True):
        session, self.motion_session = self.motion_session, None
        self.idle_motion = False
        self.note_caregiver_activity()
        if hasattr(self, "idle_button"):
            self.idle_button.text = "Iniciativa: no"
            self.idle_button.disabled = True
        if session is not None and notify_plate:
            session[0]("stop")
        if hasattr(self, "motion_button"):
            self.motion_button.text = "Marcha IA: apagada"

    def toggle_motion(self, *_):
        if self.motion_session is not None:
            self.disarm_motion()
            return
        sender = self.device_link.motion_sender
        if not self.use_api or sender is None:
            self.add_chat_bubble("Activa la API y conecta una placa habilitada para marcha de banco.", "error")
            return
        sender("arm")
        self.motion_session = (sender,)
        self.motion_button.text = "Parar marcha"
        self.idle_button.disabled = False

    def toggle_idle_motion(self, *_):
        if self.motion_session is None:
            return
        self.idle_motion = not self.idle_motion
        self.idle_button.text = "Iniciativa: sí" if self.idle_motion else "Iniciativa: no"
        self.note_caregiver_activity()
        if self.idle_motion:
            self.add_chat_bubble(
                "Si pasan dos minutos sin interacción, puedo hacer un gesto breve para llamar tu atención.",
                "felix",
            )

    def note_caregiver_activity(self):
        self._idle_request = None
        if self._idle_event is not None:
            self._idle_event.cancel()
            self._idle_event = None
        if self.idle_motion:
            self._idle_event = Clock.schedule_once(self._check_idle_motion, 120)

    def _check_idle_motion(self, _dt):
        from src.mobile.api_client import chat_with_api

        self._idle_event = None
        session = self.motion_session
        if self._stopped or not self.idle_motion or session is None:
            return
        if self._busy:
            self._idle_event = Clock.schedule_once(self._check_idle_motion, 5)
            return
        sender = session[0]
        if self.device_link.motion_sender is not sender:
            return
        request = object()
        self._idle_request = request
        started = monotonic()
        base, model, key = self.api_base_url, self.api_model, self.api_key

        def finish(result, _dt):
            if (self._stopped or self._busy or self.motion_session is not session
                    or self._idle_request is not request or self.device_link.motion_sender is not sender
                    or monotonic() - started > 15):
                return
            self._idle_request = None
            if result is not None and result[1] == "walk":
                sender("walk")
                self.add_chat_bubble("¿Sigues ahí? 🐾", "felix")

        def run():
            try:
                result = chat_with_api(
                    "Han pasado dos minutos sin interacción. Si quieres llamar al cuidador, solicita "
                    "caminar con un gesto breve de banco. Si prefieres esperar, elige ninguna acción.",
                    [], base, model, key, motion=True,
                )
            except (OSError, RuntimeError, ValueError):
                result = None
            Clock.schedule_once(partial(finish, result))

        Thread(target=run, daemon=True).start()

    def send_api_turn(self, message):
        from src.mobile.api_client import chat_with_api

        session = self.motion_session
        sender = self.device_link.motion_sender
        can_walk = session is not None and session[0] is sender
        history = list(self.chat_history)
        base, model, key = self.api_base_url, self.api_model, self.api_key

        display = self.device_link.display_sender

        def operation():
            return chat_with_api(message, history, base, model, key,
                                 motion=can_walk, expression=display is not None)

        def display_reply(result):
            if display is not None:
                reply, action, face = result
                if face and self.device_link.display_sender is display:
                    display("face", {"name": face})
            elif can_walk:
                reply, action = result
            else:
                return result
            if action and self.motion_session is session and self.device_link.motion_sender is sender:
                sender(action)
            return reply

        self._start_work(message, operation, transform=display_reply)

    def open_robot_camera(self, *_):
        if self._stopped or self._stop_camera is not None or self._camera_vision is not None:
            return
        from kivy.core.image import Image as CoreImage
        from kivy.uix.image import Image
        from src.mobile.live_vision import VisionStop, stream_vision
        from src.mobile.robot_camera import iter_video_frames

        content = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(12))
        address = TextInput(hint_text="http://dirección-local:82/stream", multiline=False)
        token = TextInput(hint_text="Token de la cámara", password=True, multiline=False)
        model = TextInput(hint_text="Identificador del modelo Gemini Live", multiline=False)
        key = TextInput(hint_text="Clave de Gemini Live (opcional para solo vídeo)",
                        password=True, multiline=False)
        connect = Button(text="Conectar vídeo")
        oled = Button(text="Mostrar fotograma en OLED", disabled=True, size_hint_y=None, height=dp(40))
        status = Label(text="La clave activa el envío continuo de vídeo a Gemini.",
                       size_hint_y=None, height=dp(36))
        observation = Label(text="", size_hint_y=None, height=dp(56))
        observation.bind(size=lambda label, size: setattr(label, "text_size", size))
        preview = Image()
        for widget in (address, token, model, key, connect):
            widget.size_hint_y = None
            widget.height = dp(40)
            content.add_widget(widget)
        for widget in (status, observation, preview, oled):
            content.add_widget(widget)
        popup = Popup(title="Cámara en vivo", content=content, size_hint=(0.96, 0.9))
        active = refresh = None
        oled_frame = None
        pending_message = ""

        def reset(message):
            nonlocal active, refresh, oled_frame, pending_message
            oled_frame = None
            oled.disabled = True
            if active is not None:
                active.set()
                active = None
            if refresh is not None:
                refresh.cancel()
                refresh = None
            preview.texture = None
            observation.text = ""
            pending_message = message
            vision = self._camera_vision
            if vision is not None and vision.finished.is_set():
                self._camera_vision = vision = None
            connect.disabled = vision is not None
            status.text = "Pausando vídeo…" if vision is not None else message

        def vision_finished(stopped, _dt):
            if self._camera_vision is not stopped:
                return
            self._camera_vision = None
            if self._stop_camera is stop_camera and active is None:
                status.text = pending_message
                connect.disabled = False

        def cleanup(*_):
            reset("")
            self._stop_camera = None

        def stop_camera(*, close=False):
            if close:
                popup.dismiss()
            else:
                reset("Vídeo pausado. Pulsa Conectar vídeo para retomarlo.")

        def show_on_oled(*_):
            from src.mobile.oled_image import encode_oled_image

            link = getattr(self, "device_link", None)
            sender = getattr(link, "display_sender", None)
            frame = oled_frame() if oled_frame is not None else None
            if sender is None or frame is None or self.motion_session is not None:
                status.text = "Conecta la placa y desactiva la marcha para enviar un fotograma."
                return
            try:
                sender("bitmap", {"data": encode_oled_image(BytesIO(frame))})
            except (ImportError, OSError, ValueError):
                status.text = "No pude adaptar el fotograma a la OLED."

        def start(*_):
            nonlocal active, refresh, oled_frame
            if self._stop_camera is not stop_camera or active is not None or self._camera_vision is not None:
                return
            url, secret = address.text.strip(), token.text.strip()
            live_model, live_key = model.text.strip(), key.text.strip()
            if not url or (live_key and not live_model):
                status.text = "Escribe la URL de vídeo y el modelo si usas una clave."
                return
            # Workers and callbacks retain their own stop signal across reconnects.
            stopped = active = VisionStop() if live_key else Event()
            latest = displayed = None
            connect.disabled = True
            status.text = "Conectando al ESP32-CAM…"
            if live_key:
                self.disarm_motion()
                observation.text = "Conectando el modelo en vivo…"

            def update(label, message, _dt):
                if active is stopped and not stopped.is_set():
                    label.text = message

            def redraw(_dt):
                nonlocal displayed
                sample = latest
                if active is stopped and not stopped.is_set() and sample is not None and sample is not displayed:
                    displayed = sample
                    preview.texture = CoreImage(BytesIO(sample[1]), ext="jpg", nocache=True).texture
                    status.text = "Vídeo en vivo"
                    oled.disabled = False

            def latest_frame():
                sample = latest
                if not stopped.is_set() and sample is not None and monotonic() - sample[0] < 2:
                    return sample[1]
                return None

            oled_frame = latest_frame

            def finish(message, _dt):
                if active is stopped:
                    reset(message)

            def camera_worker():
                nonlocal latest
                if stopped.is_set():
                    return
                message = "Vídeo interrumpido. Vuelve a conectar."
                try:
                    for frame in iter_video_frames(url, secret, stopped):
                        if stopped.is_set():
                            break
                        latest = (monotonic(), frame)
                except (OSError, ValueError) as exc:
                    message = "Vídeo interrumpido: " + str(exc)
                finally:
                    stopped.set()
                    Clock.schedule_once(partial(finish, message))

            def vision_worker():
                try:
                    if stopped.is_set():
                        return
                    stream_vision(live_key, live_model, latest_frame,
                                  stopped, lambda caption: Clock.schedule_once(
                                      partial(update, observation, caption)))
                except ImportError:
                    Clock.schedule_once(partial(update, observation, "Falta instalar websocket-client."))
                except (ValueError, RuntimeError) as exc:
                    Clock.schedule_once(partial(update, observation, str(exc)))
                finally:
                    stopped.finished.set()
                    Clock.schedule_once(partial(vision_finished, stopped))

            refresh = Clock.schedule_interval(redraw, 0.15)
            try:
                Thread(target=camera_worker, daemon=True).start()
                if live_key:
                    self._camera_vision = stopped
                    Thread(target=vision_worker, daemon=True).start()
            except RuntimeError:
                if self._camera_vision is stopped:
                    self._camera_vision = None
                reset("No se pudo iniciar el vídeo. Vuelve a conectar.")

        self._stop_camera = stop_camera
        popup.bind(on_dismiss=cleanup)
        connect.bind(on_release=start)
        oled.bind(on_release=show_on_oled)
        popup.open()

    def on_image_cmd(self, instance=None):
        self.text_input.text = GATIMAGE_COMMAND + " un gato estudioso"
        self.text_input.focus = True

    def on_help_cmd(self, instance=None):
        self.add_chat_bubble(
            "Puedo conversar si configuras una API o el servidor local de MNN Chat en ⚙︎. "
            "También puedo conectar con una placa ESP32 usando BLE, responder a caricias reales "
            "del sensor y conservar este historial en el dispositivo. Usa @gatimage si hay un motor de imágenes disponible.",
            "felix"
        )

    def process_image_command(self, message):
        prompt = re.sub(rf"^{re.escape(GATIMAGE_COMMAND)}\s*", "", message, flags=re.IGNORECASE).strip()
        if not prompt:
            prompt = "un gato digital inteligente estudiando"
        self.add_chat_bubble("Estoy preparando la imagen… 😸", "felix")
        display = self.device_link.display_sender

        def generate_image():
            if self.image_engine is None:
                from src.mobile.image_engine import ImageEngine
                self.image_engine = ImageEngine()
            return self.image_engine.generate_image(prompt)
        def show_image(path):
            if (display is not None and self.device_link.display_sender is display
                    and self.motion_session is None and Path(path).is_file()):
                try:
                    from src.mobile.oled_image import encode_oled_image
                    display("bitmap", {"data": encode_oled_image(path)})
                except (ImportError, OSError, ValueError):
                    self.add_chat_bubble("No pude adaptar esta imagen a la pantalla OLED.", "error")
            return path

        self._start_work(message, generate_image, image=True, transform=show_image)

    def _start_work(self, message, operation, image=False, transform=None):
        if self._busy or self._stopped:
            return
        generation = self._generation
        self._busy = True
        self.send_btn.disabled = True
        self.send_btn.text = "…"

        def finish(result, error, dt):
            if self._stopped:
                return
            self._busy = False
            self.send_btn.disabled = False
            self.send_btn.text = "➤"
            if generation != self._generation:
                return
            if error is not None:
                self.add_chat_bubble("No pude terminar eso: {}".format(error), "error")
                return
            if transform is not None:
                result = transform(result)
            response = "Imagen guardada: {}".format(result) if image else result
            self.remember_turn(message, response)
            if self.history_error:
                self.add_chat_bubble(self.history_error, "error")
            self.add_chat_bubble(response, "felix")

        def run():
            try:
                result = operation()
            except Exception as exc:
                callback = partial(finish, None, str(exc))
            else:
                callback = partial(finish, result, None)
            Clock.schedule_once(callback, 0)

        try:
            Thread(target=run, daemon=True).start()
        except RuntimeError as exc:
            finish(None, str(exc), 0)

    def on_pause(self):
        if self._stop_camera is not None:
            self._stop_camera()
        self.disarm_motion()
        return True

    def on_stop(self):
        self._stopped = True
        if self._stop_camera is not None:
            self._stop_camera(close=True)
        self.disarm_motion()
        self.api_key = ""
        if hasattr(self, "device_link"):
            self.device_link.close()

    def process_help_command(self):
        self.on_help_cmd()

    def add_chat_bubble(self, text, sender):
        """Dibuja mensajes como tarjetas redondeadas tipo chat."""
        if not hasattr(self, "chat_box") or not KIVY_AVAILABLE:
            return
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(62),
                        spacing=dp(8), padding=(dp(2), dp(2)))
        bubble = BoxLayout(orientation="vertical", size_hint_x=0.88, size_hint_y=None,
                           height=dp(62), padding=(dp(13), dp(9)), spacing=dp(3))
        shade = COLORS["user"] if sender == "user" else (
            (0.28, 0.12, 0.15, 1) if sender == "error" else COLORS["bubble"])
        with bubble.canvas.before:
            Color(*shade)
            bubble._card = RoundedRectangle(pos=bubble.pos, size=bubble.size,
                                            radius=[dp(14)])
        bubble.bind(pos=lambda widget, pos: setattr(widget._card, "pos", pos),
                    size=lambda widget, size: setattr(widget._card, "size", size))
        name = Label(text="Tú" if sender == "user" else ("Aviso" if sender == "error" else "😸 Félix"),
                     size_hint_y=None, height=dp(18), color=COLORS["accent"] if sender != "error" else COLORS["error"],
                     font_size="11sp", bold=True, halign="left", valign="middle")
        name.bind(size=lambda label, size: setattr(label, "text_size", size))
        body = Label(text=str(text), size_hint_y=None, color=COLORS["text"],
                     font_size="14sp", halign="left", valign="top", markup=False)
        body.bind(width=lambda label, width: setattr(label, "text_size", (max(1, width), None)))
        body.bind(texture_size=lambda label, size: setattr(label, "height", max(dp(22), size[1] + dp(4))))
        bubble.add_widget(name)
        bubble.add_widget(body)

        def resize(*_):
            bubble.height = name.height + body.height + dp(24)
            row.height = bubble.height + dp(4)
        body.bind(texture_size=lambda *_: resize())
        if sender == "user":
            row.add_widget(Widget())
            row.add_widget(bubble)
        else:
            row.add_widget(bubble)
            row.add_widget(Widget())
        self.chat_box.add_widget(row)
        Clock.schedule_once(lambda _dt: setattr(self.chat_scroll, "scroll_y", 0), 0.05)

    def clear_chat(self, instance=None):
        if not hasattr(self, "chat_box"):
            return
        self._generation += 1
        self.chat_box.clear_widgets()
        self.forget_history()
        self.add_chat_bubble("Nuevo chat. ¿Qué vamos a descubrir hoy? 😸", "felix")
        if self.history_error:
            self.add_chat_bubble(self.history_error, "error")


# =============================================================================
# INTERFAZ CONSOLA (Fallback)
# =============================================================================

class FelixConsole(PersistentChatHistory):
    """Interfaz por consola para testing sin Kivy."""

    def __init__(self):
        self.chat_engine = ChatEngine()
        self.image_engine = None
        self.init_history()

    def run(self):
        """Loop principal de consola."""
        print("\n" + "="*50)
        print("🐱 GatoGPT Félix - Versión Mobile")
        print("Optimizado para Snapdragon 8 Gen2")
        print("="*50)
        print("\nComandos:")
        print(f"  {GATIMAGE_COMMAND} <prompt> - Generar imagen")
        print(f"  {HELP_COMMAND}              - Mostrar ayuda")
        print(f"  {CLEAR_COMMAND}              - Limpiar chat")
        print(f"  {QUIT_COMMAND}               - Salir")
        print("="*50 + "\n")
        
        # Mensaje de bienvenida
        print(f"🐱 {FELIX_WELCOME_MESSAGE}\n")
        for message, response in self.chat_history:
            print(f"Tú: {message}\nFélix: {response}\n")
        if self.history_error:
            print(self.history_error)

        while True:
            try:
                user_input = input("🐱 Tú: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() == QUIT_COMMAND:
                    print(f"\n🐱 {FELIX_GOODBYE_MESSAGE}")
                    break
                
                if user_input.lower() == CLEAR_COMMAND:
                    self.forget_history()
                    print(self.history_error or "\n✨ Chat limpiado.\n")
                    continue
                
                if user_input.lower() == HELP_COMMAND:
                    self.on_help_cmd()
                    continue
                
                if user_input.lower().startswith(GATIMAGE_COMMAND):
                    self.process_image_command(user_input)
                    continue
                
                response = self.chat_engine.chat(user_input, self.chat_history)
                self.remember_turn(user_input, response)
                if self.history_error:
                    print(self.history_error)
                print(f"\n{response}\n")
            
            except KeyboardInterrupt:
                print(f"\n\n🐱 {FELIX_GOODBYE_MESSAGE}")
                break
            except Exception as e:
                print(f"❌ Error: {e}")

    def on_help_cmd(self):
        """Muestra la ayuda."""
        help_text = (
            "🐱 Comandos disponibles:\n\n"
            f"• {GATIMAGE_COMMAND} <texto> - Generar imagen\n"
            f"• {HELP_COMMAND} - Mostrar esta ayuda\n"
            f"• {CLEAR_COMMAND} - Limpiar el chat\n"
            f"• {QUIT_COMMAND} - Salir"
        )
        print(help_text)

    def process_image_command(self, message: str):
        """Procesa comando @gatimage."""
        prompt = re.sub(rf"^{re.escape(GATIMAGE_COMMAND)}\s*", "", message, flags=re.IGNORECASE).strip()
        
        if not prompt:
            prompt = "un gato digital inteligente estudiando"
        
        print(f"\n🎨 Generando imagen: '{prompt}'...")
        print("(esto puede tardar 30-60 segundos)")
        
        try:
            if self.image_engine is None:
                from src.mobile.image_engine import ImageEngine

                self.image_engine = ImageEngine()
            image_path = self.image_engine.generate_image(prompt)
            self.remember_turn(message, f"Imagen generada: {image_path}")
            if self.history_error:
                print(self.history_error)
            print(f"✅ Imagen guardada en: {image_path}")
        except Exception as e:
            print(f"❌ Error generando imagen: {e}")


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    if KIVY_AVAILABLE:
        # Intentar ejecutar la app de Kivy
        try:
            FelixMobileApp().run()
        except Exception as e:
            print(f"❌ Error al ejecutar Kivy: {e}")
            print("Falling back a modo consola...")
            FelixConsole().run()
    else:
        # Modo consola
        FelixConsole().run()

