"""Cliente BLE NUS para detectar y enlazar la placa real de Félix."""
import asyncio
from threading import Thread, Event
from src.core.device_protocol import MAX_MESSAGE_BYTES, decode_message, encode_message, ProtocolError
from src.core.touch import touch_reply

SERVICE = '6e400001-b5a3-f393-e0a9-e50e24dcca9e'
RX = '6e400002-b5a3-f393-e0a9-e50e24dcca9e'
TX = '6e400003-b5a3-f393-e0a9-e50e24dcca9e'
FELIX_NAMES = ('felix', 'félix', 'gatogpt')


class LineReceiver:
    def __init__(self):
        self.pending = bytearray()

    def feed(self, data):
        messages = []
        for byte in data:
            if byte == 10:
                if self.pending:
                    try:
                        messages.append(decode_message(bytes(self.pending)))
                    except (ProtocolError, ValueError):
                        pass
                self.pending = bytearray()
            elif self.pending is not None:
                if len(self.pending) < MAX_MESSAGE_BYTES:
                    self.pending.append(byte)
                else:
                    self.pending = None
        return messages


class DeviceLink:
    def __init__(self, on_status, on_message):
        self.on_status, self.on_message = on_status, on_message
        self.thread = None
        self.scan_thread = None
        self.stop_event = Event()
        self.motion_sender = None
        self.display_sender = None

    def scan(self, on_devices):
        """Escanea BLE y entrega solo anuncios con nombre de Félix/GatoGPT."""
        if self.scan_thread and self.scan_thread.is_alive():
            return
        self.scan_thread = Thread(target=self._scan_run, args=(on_devices,), daemon=True)
        self.scan_thread.start()

    def _scan_run(self, on_devices):
        try:
            devices = asyncio.run(self._discover())
            self.on_status('Selecciona la placa Félix encontrada' if devices else
                           'No vi una placa llamada Félix. Enciéndela y vuelve a buscar.')
            on_devices(devices, None)
        except Exception as exc:
            self.on_status('No pude buscar placas BLE: {}'.format(exc))
            on_devices([], str(exc))

    async def _discover(self):
        from bleak import BleakScanner
        self.on_status('Buscando ESP32 de Félix…')
        found = await BleakScanner.discover(timeout=8)
        devices = []
        seen = set()
        for device in found:
            name = (getattr(device, 'name', None) or '').strip()
            address = (getattr(device, 'address', None) or '').strip()
            if not address or not any(token in name.casefold() for token in FELIX_NAMES):
                continue
            if address not in seen:
                seen.add(address)
                devices.append({'name': name or 'Félix', 'address': address})
        return devices

    def connect(self, address):
        if self.thread and self.thread.is_alive():
            return
        if not address.strip():
            self.on_status('Elige una placa detectada por Bluetooth')
            return
        self.stop_event.clear()
        self.thread = Thread(target=self._run, args=(address.strip(),), daemon=True)
        self.thread.start()

    def close(self):
        self.stop_event.set()

    def _run(self, address):
        try:
            asyncio.run(self._session(address))
        except Exception as exc:
            self.on_status('Error BLE: {}'.format(exc))
        else:
            self.on_status('Desconectado')
        finally:
            self.motion_sender = None
            self.display_sender = None

    async def _session(self, address, client_factory=None, scanner=None):
        if client_factory is None:
            from bleak import BleakClient, BleakScanner
            client_factory, scanner = BleakClient, BleakScanner
        self.on_status('Conectando con la placa…')
        device = await scanner.find_device_by_address(address, timeout=10)
        if device is None:
            raise RuntimeError('Placa no encontrada; comprueba que siga encendida y cerca')
        if self.stop_event.is_set():
            return
        receiver = LineReceiver()
        inbox = asyncio.Queue(maxsize=32)
        loop = asyncio.get_running_loop()

        def enqueue(data):
            for message in receiver.feed(data):
                if inbox.full():
                    self.on_status('Cola BLE llena; desconecta y vuelve a conectar')
                    self.stop_event.set()
                    return
                inbox.put_nowait(message)

        def notify(_, data):
            loop.call_soon_threadsafe(enqueue, bytes(data))

        async with client_factory(device) as client:
            service = client.services.get_service(SERVICE)
            if service is None or service.get_characteristic(RX) is None or service.get_characteristic(TX) is None:
                raise RuntimeError('La placa no anuncia el servicio BLE de Félix (NUS)')
            await client.start_notify(TX, notify)

            async def write(raw):
                for offset in range(0, len(raw), 20):
                    await client.write_gatt_char(RX, raw[offset:offset+20], response=True)

            await write(encode_message('hello', {}, 'hello-1'))
            pending = []
            deadline = loop.time() + 5
            while True:
                try:
                    message = await asyncio.wait_for(inbox.get(), max(0.01, deadline-loop.time()))
                except asyncio.TimeoutError:
                    # wait_for lanza asyncio.TimeoutError al vencer el plazo; sin
                    # este catch sube a _run y el usuario ve "Error BLE: " vacío.
                    raise TimeoutError('La placa no confirmó el protocolo') from None
                if message['type'] == 'hello_ack' and message.get('request_id') == 'hello-1':
                    break
                if message['type'] == 'touch_event':
                    if len(pending) >= 32:
                        raise RuntimeError('Demasiados eventos antes de confirmar el protocolo')
                    pending.append(message)
                if self.stop_event.is_set():
                    return
                if loop.time() >= deadline:
                    raise TimeoutError('La placa no confirmó el protocolo')
            motion_epoch = message.get('payload', {}).get('motion_epoch')
            motion_queue = []

            def set_motion(action, epoch):
                if not client.is_connected or self.stop_event.is_set():
                    return
                if action == 'stop':
                    motion_queue[:] = [(action, epoch)]
                elif epoch == motion_epoch and len(motion_queue) < 2:
                    motion_queue.append((action, epoch))

            def send_motion(action):
                if action not in ('arm', 'walk', 'stop') or self.stop_event.is_set():
                    return
                try:
                    loop.call_soon_threadsafe(set_motion, action, motion_epoch)
                except RuntimeError:
                    return

            if type(motion_epoch) is int:
                self.motion_sender = send_motion
            next_display = None

            def set_display(raw):
                nonlocal next_display
                next_display = raw

            def send_display(kind, payload):
                if kind not in ('face', 'bitmap') or self.stop_event.is_set():
                    return
                try:
                    loop.call_soon_threadsafe(set_display, encode_message(kind, payload))
                except (RuntimeError, ProtocolError):
                    return

            self.display_sender = send_display
            self.on_status('Conectado a Félix')
            while client.is_connected and not self.stop_event.is_set():
                if motion_queue:
                    action, epoch = motion_queue.pop(0)
                    await write(encode_message('motion', {'action': action, 'epoch': epoch}))
                elif next_display is not None:
                    raw, next_display = next_display, None
                    await write(raw)
                try:
                    message = pending.pop(0) if pending else await asyncio.wait_for(inbox.get(), 0.2)
                except asyncio.TimeoutError:
                    continue
                if message['type'] == 'diagnostic':
                    epoch = message.get('payload', {}).get('motion_epoch')
                    if type(epoch) is int and type(motion_epoch) is int and epoch > motion_epoch:
                        motion_epoch = epoch
                        motion_queue.clear()
                if message['type'] == 'touch_event':
                    try:
                        reply = touch_reply(encode_message(message['type'], message.get('payload'), message.get('request_id')))
                    except ProtocolError:
                        continue
                    await write(reply)
                self.on_message(message)
