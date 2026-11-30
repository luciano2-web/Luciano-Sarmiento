"""Regresiones de app: API null y deteccion de Kivy sin garden-matplotlib."""
import unittest
from unittest.mock import patch

from src.mobile.api_client import chat_with_api


class ApiNullTests(unittest.TestCase):
    def test_null_content_is_not_rendered_as_None(self):
        """content: null debe reportar respuesta vacia, no el string 'None'."""
        import json

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps({"choices": [{"message": {"content": None}}]}).encode()

        with patch("src.mobile.api_client.urlopen", return_value=FakeResponse()):
            with self.assertRaises(RuntimeError) as ctx:
                chat_with_api("hola", [], "https://api.example.com/v1", "test-model", "sk-test")
        self.assertIn("vacía", str(ctx.exception))


class KivyDetectionTests(unittest.TestCase):
    def test_no_garden_import_in_gui_detection(self):
        """Un import opcional no usado no debe desactivar KIVY_AVAILABLE."""
        source = open("gatogpt_felix_mobile.py", encoding="utf-8").read()
        self.assertNotIn("from kivy.garden.matplotlib.backend_kivyagg", source)
        self.assertNotIn("Image as KivyImage", source)


if __name__ == "__main__":
    unittest.main()
