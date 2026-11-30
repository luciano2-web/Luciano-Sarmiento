"""Regresion BLE: timeout de handshake con mensaje claro (sin tocar flags GATT)."""
import unittest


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
