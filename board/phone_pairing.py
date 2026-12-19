"""Headless, phone-only BlueZ pairing agent. Never sets Device1.Trusted."""
import logging
import signal
import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
from phone_policy import ADAPTER, UUID, permitted

IFACE = "org.bluez.Agent1"
PATH = "/lab/ircv/ventuno/phone_pairing"
PROP = "org.freedesktop.DBus.Properties"
BT = "org.bluez.Adapter1"


def reject():
    raise dbus.DBusException("Not an allowed phone operation", name="org.bluez.Error.Rejected")


class Agent(dbus.service.Object):
    def __init__(self, bus, loop):
        super().__init__(bus, PATH)
        self.loop = loop
        self.owner = bus.get_name_owner("org.bluez")

    def authorize(self, sender, device, service=None):
        if sender != self.owner:
            reject()
        if service is not None and str(service).lower() != UUID:
            reject()
        if not permitted(device, pairing=service is None):
            logging.info("Denied unknown, blocked or non-phone device")
            reject()
        logging.info("Phone pairing permitted" if service is None else "Phone FPV service permitted")

    @dbus.service.method(IFACE, in_signature="o", out_signature="", sender_keyword="sender")
    def RequestAuthorization(self, device, sender=None):
        self.authorize(sender, device)

    @dbus.service.method(IFACE, in_signature="ou", out_signature="", sender_keyword="sender")
    def RequestConfirmation(self, device, passkey, sender=None):
        self.authorize(sender, device)

    @dbus.service.method(IFACE, in_signature="os", out_signature="", sender_keyword="sender")
    def AuthorizeService(self, device, uuid, sender=None):
        self.authorize(sender, device, uuid)

    @dbus.service.method(IFACE, in_signature="o", out_signature="s")
    def RequestPinCode(self, device):
        reject()

    @dbus.service.method(IFACE, in_signature="o", out_signature="u")
    def RequestPasskey(self, device):
        reject()

    @dbus.service.method(IFACE, in_signature="os", out_signature="")
    def DisplayPinCode(self, device, pincode):
        reject()

    @dbus.service.method(IFACE, in_signature="ouq", out_signature="")
    def DisplayPasskey(self, device, passkey, entered):
        reject()

    @dbus.service.method(IFACE, in_signature="", out_signature="")
    def Cancel(self):
        pass

    @dbus.service.method(IFACE, in_signature="", out_signature="", sender_keyword="sender")
    def Release(self, sender=None):
        if sender == self.owner:
            self.loop.quit()


def main(loop=None):
    if loop is None:
        DBusGMainLoop(set_as_default=True)
        loop = GLib.MainLoop()
    bus = dbus.SystemBus()
    manager = dbus.Interface(bus.get_object("org.bluez", "/org/bluez"), "org.bluez.AgentManager1")
    adapter = dbus.Interface(bus.get_object("org.bluez", ADAPTER), PROP)
    agent = Agent(bus, loop)
    manager.RegisterAgent(PATH, "NoInputNoOutput")
    manager.RequestDefaultAgent(PATH)
    bus.add_signal_receiver(lambda _name, old, new: loop.quit() if old == agent.owner else None,
        dbus_interface="org.freedesktop.DBus", signal_name="NameOwnerChanged", arg0="org.bluez")
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, loop.quit)

    def ensure_visible():
        try:
            state = adapter.GetAll(BT, timeout=2)
            if not state["Powered"]:
                return True
            for field, value in (("PairableTimeout", dbus.UInt32(0)),
                                 ("DiscoverableTimeout", dbus.UInt32(0)),
                                 ("Pairable", dbus.Boolean(True)),
                                 ("Discoverable", dbus.Boolean(True))):
                if state[field] != value:
                    adapter.Set(BT, field, value, timeout=2)
            return True
        except dbus.DBusException:
            loop.quit()
            return False

    try:
        if not ensure_visible():
            raise RuntimeError("Bluetooth adapter unavailable")
        logging.info("BlueZ phone-only NoInputNoOutput default agent registered")
        GLib.timeout_add_seconds(10, ensure_visible)
        loop.run()
    finally:
        try:
            if bus.get_name_owner("org.bluez") == agent.owner:
                adapter.Set(BT, "Discoverable", dbus.Boolean(False))
                adapter.Set(BT, "Pairable", dbus.Boolean(False))
                adapter.Set(BT, "DiscoverableTimeout", dbus.UInt32(180))
                manager.UnregisterAgent(PATH)
        except dbus.DBusException:
            pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    main()
