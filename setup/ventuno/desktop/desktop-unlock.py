"""Open the GNOME login collection before the graphical session starts."""
import os
import resource
import stat
import sys
from pathlib import Path

import gi
from cryptography.fernet import Fernet

gi.require_version("Secret", "1")
from gi.repository import GLib, Gio, Secret

resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
os.umask(0o077)
directory = Path.home() / ".local/share/desktop-unlock"
keyfile = directory / "local.key"
credential = directory / "login.credential"
IFACE = "org.gnome.keyring.InternalUnsupportedGuiltRiddenInterface"
SERVICE = "org.freedesktop.secrets"
ENDPOINT = "/org/freedesktop/secrets"


def session():
    svc = Secret.Service.get_sync(Secret.ServiceFlags.OPEN_SESSION, None)
    if svc.get_session_algorithms() == "plain":
        raise RuntimeError("A protected session is required")
    col = Secret.Collection.for_alias_sync(svc, "login", Secret.CollectionFlags.NONE, None)
    if not col or not col.get_object_path().endswith("/login"):
        raise RuntimeError("No login collection")
    return svc, col.get_object_path()


def status(svc, path):
    return svc.get_connection().call_sync(
        SERVICE, path, "org.freedesktop.DBus.Properties", "Get",
        GLib.Variant("(ss)", ("org.freedesktop.Secret.Collection", "Locked")),
        GLib.VariantType.new("(v)"), Gio.DBusCallFlags.NONE, 6000, None
    ).unpack()[0]


def invoke(svc, path, method, *values):
    args = [GLib.Variant("o", path)]
    for value in values:
        args.append(svc.encode_dbus_secret(Secret.Value.new(value, -1, "text/plain")))
    svc.get_connection().call_sync(
        SERVICE, ENDPOINT, IFACE, method, GLib.Variant.new_tuple(*args),
        GLib.VariantType.new("()"), Gio.DBusCallFlags.NONE, 10000, None
    )


def private(path, kind=stat.S_ISREG):
    info = path.lstat()
    if info.st_uid != os.getuid() or not kind(info.st_mode) or info.st_mode & 0o077:
        raise RuntimeError("Unsafe credential permissions")


def local_secret():
    # The same logged-in user can read both files. This is for unattended
    # login, and does not protect against access to the account or the disk.
    private(directory, stat.S_ISDIR)
    private(keyfile)
    private(credential)
    return Fernet(keyfile.read_bytes()).decrypt(credential.read_bytes()).decode("utf-8")


def enroll(svc, path, current, new):
    if not current or not new:
        raise ValueError("Missing password")
    directory.mkdir(exist_ok=True, mode=0o700, parents=True)
    private(directory, stat.S_ISDIR)
    if keyfile.exists() or credential.exists():
        raise FileExistsError("Already configured")
    wrapping = Fernet.generate_key()
    token = Fernet(wrapping).encrypt(new.encode("utf-8"))
    for dest, content in ((keyfile, wrapping), (credential, token)):
        with dest.open("xb") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
    fd = os.open(directory, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    if local_secret() != new:
        raise RuntimeError("Failed to verify local credential")
    try:
        invoke(svc, path, "ChangeWithMasterPassword", current, new)
    except GLib.Error as err:
        if Gio.DBusError.get_remote_error(err) == "org.gnome.keyring.Error.Denied":
            credential.unlink()
            keyfile.unlink()
        raise


def main():
    svc, path = session()
    if sys.argv[1:] == ["--status"]:
        print("locked" if status(svc, path) else "unlocked")
        return
    if sys.argv[1:] == ["--enroll"]:
        import getpass
        with open("/dev/tty", "w") as tty:
            old = getpass.getpass("Current login keyring password: ", stream=tty)
            new = getpass.getpass("New login keyring password: ", stream=tty)
        enroll(svc, path, old, new)
        del old, new
    elif sys.argv[1:]:
        raise ValueError("Unknown option")
    secret = local_secret()
    if status(svc, path):
        invoke(svc, path, "UnlockWithMasterPassword", secret)
    if status(svc, path):
        raise RuntimeError("Still locked")
    print("Login collection available")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Keyring operation failed:", type(exc).__name__, file=sys.stderr)
        if isinstance(exc, GLib.Error):
            print(Gio.DBusError.get_remote_error(exc), file=sys.stderr)
        sys.exit(1)
