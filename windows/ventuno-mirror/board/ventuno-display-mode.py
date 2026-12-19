"""Select a GNOME RDP virtual display only while no physical output is active."""
from pathlib import Path
import os
import socket
import sys
from gi.repository import GLib, Gio

SCHEMA = 'org.gnome.desktop.remote-desktop.rdp'
DISPLAY_CONFIG = 'org.gnome.Mutter.DisplayConfig'


def find_mode(root):
    for status in root.glob('card*-*/status'):
        if 'writeback' in status.parent.name.lower():
            continue
        try:
            if status.read_text().strip() != 'connected':
                continue
            enabled = status.with_name('enabled')
            if not enabled.exists() or enabled.read_text().strip() == 'enabled':
                return 'mirror-primary'
        except OSError:
            continue
    return 'extend'


def main():
    settings = Gio.Settings.new(SCHEMA)
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    def refresh():
        mode = find_mode(Path('/sys/class/drm'))
        if settings.get_string('screen-share-mode') != mode:
            if not settings.set_string('screen-share-mode', mode):
                raise RuntimeError('Cannot select desktop sharing mode')
            Gio.Settings.sync()
            print('RDP screen mode:', mode, flush=True)
        return False
    def changed(*args):
        GLib.timeout_add(500, refresh)
    def check():
        refresh()
        return True
    bus.signal_subscribe(DISPLAY_CONFIG, DISPLAY_CONFIG, 'MonitorsChanged',
                         '/org/gnome/Mutter/DisplayConfig', None,
                         Gio.DBusSignalFlags.NONE, changed)
    GLib.timeout_add_seconds(12, check)
    refresh()
    addr = os.getenv('NOTIFY_SOCKET')
    if addr:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.sendto(b'READY=1', ('\0' + addr[1:]) if addr.startswith('@') else addr)
    GLib.MainLoop().run()


if __name__ == '__main__':
    main()
