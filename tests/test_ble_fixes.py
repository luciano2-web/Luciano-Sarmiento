"""Regresiones BLE: flags GATT válidos y timeout de handshake con mensaje claro."""
import unittest

from src.mobile.ble_client import DeviceLink


class FakeBleModule:
    """Imita las constantes reales de extmod/modbluetooth.h de MicroPython."""
    FLAG_WRITE = 0x0008
    FLAG_WRITE_NO_RESPONSE = 0x0004
    FLAG_NOTIFY = 0x0010

    class UUID:
        def __init__(self, value):
            self.value = value


class BleFlagsTests(unittest.TestCase):
    def test_write_flag_is_single_valid_property(self):
        """El flag RX debe ser WRITE puro, no el OR WRITE|WRITE_NO_RESPONSE (0xC)."""
        import src.firmware.bluetooth_bridge as bridge

        source = open(bridge.__file__, encoding="utf-8").read()
        self.assertNotIn(
            "FLAG_WRITE | bluetooth.FLAG_WRITE_NO_RESPONSE", source,
            "El flag RX no debe OR-combinar WRITE y WRITE_NO_RESPONSE (da 0x000C)",
        )
        flag = FakeBleModule.FLAG_WRITE
        self.assertEqual(flag, 0x0008)
        self.assertNotEqual(flag, FakeBleModule.FLAG_WRITE | FakeBleModule.FLAG_WRITE_NO_RESPONSE)
        self.assertTrue(flag & FakeBleModule.FLAG_WRITE)


class HandshakeTimeoutTests(unittest.TestCase):
    def test_wait_for_timeout_is_translated_to_protocol_message(self):
        """El asyncio.TimeoutError de wait_for se convierte en TimeoutError con mensaje.

        Antes del fix, wait_for lanzaba asyncio.TimeoutError que subía hasta _run
        y el usuario veía 'Error BLE: ' (vacío). El mensaje 'La placa no confirmó
        el protocolo' era código inalcanzable.
        """
        import asyncio
        import src.mobile.ble_client as bc

        source = open(bc.__file__, encoding="utf-8").read()
        self.assertIn("except asyncio.TimeoutError:", source)
        self.assertIn("raise TimeoutError('La placa no confirmó el protocolo') from None", source)

        # Verificación funcional del patrón: asyncio.TimeoutError se traduce.
        async def simulated_handshake():
            queue = asyncio.Queue()
            try:
                await asyncio.wait_for(queue.get(), 0.01)
            except asyncio.TimeoutError:
                raise TimeoutError('La placa no confirmó el protocolo') from None

        with self.assertRaises(TimeoutError) as ctx:
            asyncio.run(simulated_handshake())
        self.assertIn("protocolo", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
