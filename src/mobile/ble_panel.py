"""Panel de Bluetooth para encontrar la placa ESP32 real de Félix."""
from functools import partial
from src.mobile.ble_client import DeviceLink


def install_ble_panel(app, root):
    from kivy.clock import Clock
    from kivy.metrics import dp
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.button import Button
    from kivy.uix.label import Label
    from kivy.uix.popup import Popup
    from kivy.uix.scrollview import ScrollView

    panel = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48), spacing=dp(8),
                      padding=(dp(10), dp(4)))
    status = Label(text='Placa Félix · desconectada', halign='left', valign='middle',
                   color=(0.75, 0.82, 0.91, 1), font_size='12sp')
    status.bind(size=lambda label, size: setattr(label, 'text_size', size))
    scan_button = Button(text='Buscar placa', size_hint_x=None, width=dp(116),
                         background_normal='', background_color=(0.19, 0.45, 0.96, 1),
                         color=(1, 1, 1, 1), font_size='12sp')
    disconnect = Button(text='Desconectar', size_hint_x=None, width=dp(104),
                        background_normal='', background_color=(0.22, 0.27, 0.35, 1),
                        color=(0.9, 0.93, 0.98, 1), font_size='12sp')

    def update_status(text, dt):
        if not app._stopped:
            status.text = text
            if text != "Conectado a Félix":
                app.disarm_motion()

    def update_message(message, dt):
        if app._stopped:
            return
        if message['type'] == 'diagnostic' and 'motion_epoch' in message.get('payload', {}):
            app.disarm_motion(notify_plate=False)
        if message['type'] == 'touch_event':
            gesture = message.get('payload', {}).get('gesture')
            if gesture == 'annoyed':
                app.disarm_motion(notify_plate=False)
            if gesture in ('pet', 'annoyed'):
                app.note_caregiver_activity()
                app.touch_face.text = 'Félix reaccionó al toque · ' + ('😸 contento' if gesture == 'pet' else '😾 sorprendido')
                Clock.schedule_once(lambda _dt: setattr(app.touch_face, 'text', 'Tu compañero felino está aquí'), 3)

    link = DeviceLink(
        lambda text: Clock.schedule_once(partial(update_status, text)),
        lambda msg: Clock.schedule_once(partial(update_message, msg)),
    )

    def show_devices(devices, error):
        def present(_dt):
            if app._stopped:
                return
            if not devices:
                if error:
                    status.text = 'Revisa permisos y Bluetooth encendido'
                return
            content = BoxLayout(orientation='vertical', spacing=dp(8), padding=dp(12))
            content.add_widget(Label(text='Elige la placa ESP32 que anuncia Félix',
                                     size_hint_y=None, height=dp(44), color=(0.12, 0.16, 0.23, 1)))
            scroll = ScrollView()
            rows = BoxLayout(orientation='vertical', spacing=dp(6), size_hint_y=None)
            rows.bind(minimum_height=rows.setter('height'))
            popup = Popup(title='Placas Bluetooth cercanas', content=content,
                          size_hint=(0.9, 0.65), auto_dismiss=True)
            for device in devices:
                choice = Button(text='🐱  {}\n{}'.format(device['name'], device['address']),
                                size_hint_y=None, height=dp(64), background_normal='',
                                background_color=(0.9, 0.94, 1, 1),
                                color=(0.12, 0.16, 0.23, 1), halign='left')
                choice.bind(on_release=lambda _btn, item=device: (popup.dismiss(), link.connect(item['address'])))
                rows.add_widget(choice)
            scroll.add_widget(rows)
            content.add_widget(scroll)
            popup.open()
        Clock.schedule_once(present, 0)

    def request_and_scan(*_):
        if app._stopped:
            return
        from kivy.utils import platform
        if platform == 'android':
            try:
                from android.permissions import request_permissions
                from jnius import autoclass
                sdk = autoclass('android.os.Build$VERSION').SDK_INT
                permissions = (['android.permission.BLUETOOTH_SCAN', 'android.permission.BLUETOOTH_CONNECT']
                               if sdk >= 31 else ['android.permission.ACCESS_FINE_LOCATION'])

                def granted(names, results):
                    if results and all(results):
                        Clock.schedule_once(lambda _dt: None if app._stopped else link.scan(show_devices))
                    else:
                        Clock.schedule_once(partial(update_status, 'Permiso Bluetooth denegado; se necesita para buscar'))
                request_permissions(permissions, granted)
            except Exception as exc:
                status.text = 'No pude pedir permiso BLE: {}'.format(exc)
        else:
            link.scan(show_devices)

    scan_button.bind(on_release=request_and_scan)
    disconnect.bind(on_release=lambda *_: (app.disarm_motion(), link.close()))
    panel.add_widget(status)
    panel.add_widget(scan_button)
    panel.add_widget(disconnect)
    root.add_widget(panel)
    return link
