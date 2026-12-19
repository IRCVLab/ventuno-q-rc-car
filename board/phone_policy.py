"""BlueZ permissions for this board's phone controller only."""
import dbus

UUID = "776835bf-3e2f-45de-bc9b-c84590027f8f"
ADAPTER = "/org/bluez/hci0"


def phone_allowed(props, *, pairing=False):
    # Bluetooth Class of Device major class 0x02. Reject unknown classes.
    if props.get("Blocked") or (int(props.get("Class", 0)) >> 8) & 0x1f != 2:
        return False
    return bool(pairing or props.get("Paired") or props.get("Bonded"))


def permitted(device, *, pairing=False):
    if not str(device).startswith(ADAPTER + "/dev_"):
        return False
    bus = None
    try:
        bus = dbus.SystemBus(private=True)
        obj = bus.get_object("org.bluez", device, introspect=False)
        props = dbus.Interface(obj, "org.freedesktop.DBus.Properties").GetAll(
            "org.bluez.Device1", timeout=1)
        return phone_allowed(props, pairing=pairing)
    except (dbus.DBusException, ValueError, TypeError):
        return False
    finally:
        if bus:
            bus.close()
