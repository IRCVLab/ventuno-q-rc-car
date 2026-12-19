#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
lib="$HOME/.local/libexec"
systemctl --user daemon-reload
if [[ ! -s "$HOME/.local/share/desktop-unlock/login.credential" ]]; then
    /usr/bin/python3 -IB - "$lib/desktop-unlock.py" <<'PY'
import runpy,subprocess,sys
helper=runpy.run_path(sys.argv[1])
def ask(title):
    return subprocess.check_output(['zenity','--password','--title='+title],text=True).rstrip('\n')
old=ask("현재 GNOME 로그인 키링 비밀번호")
new=ask("자동 시작용 새 키링 비밀번호 (계정 암호와 다르게 설정)")
if old==new or not new or ask("새 키링 비밀번호 확인")!=new:
    raise SystemExit('Keyring passwords must be different and confirmation must match')
svc,path=helper['session']()
helper['enroll'](svc,path,old,new)
PY
fi
systemctl --user enable --now desktop-unlock.service
/usr/bin/python3 -IB "$lib/desktop-unlock.py" --status | grep -qx unlocked
# Apply only the board's RDP firewall table. Never flush the global ruleset.
sudo nft -c -f "$here/ventuno-rdp-local.nft"
sudo install -m600 "$here/ventuno-rdp-local.nft" /etc/
sudo install -m644 "$here/ventuno-rdp-local.service" /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ventuno-rdp-local.service
sudo systemctl reload ventuno-rdp-local.service
cert="$HOME/.local/share/gnome-remote-desktop/ventuno"
mkdir -p "$(dirname "$cert")"
if [[ ! -e $cert.key && ! -e $cert.crt ]]; then
    openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/CN=$(hostname)" \
        -keyout "$cert.key" -out "$cert.crt" 2>/dev/null
fi
[[ -s $cert.key && -s $cert.crt ]]
grdctl rdp set-port 3389
grdctl rdp disable-port-negotiation
grdctl rdp set-tls-cert "$cert.crt"
grdctl rdp set-tls-key "$cert.key"
# Use the same local GNOME secret schema as grdctl. Do not expose passwords in argv.
if ! LC_ALL=C grdctl status --show-credentials 2>/dev/null | grep -Eq 'Password:[[:space:]]+[^ (]'; then
    /usr/bin/python3 -IB - <<'PY'
import getpass, secrets, gi
gi.require_version('Secret','1')
from gi.repository import Secret, GLib
schema=Secret.Schema.new("org.gnome.RemoteDesktop.RdpCredentials", Secret.SchemaFlags.NONE, {})
entry=GLib.Variant('a{sv}',{'username': GLib.Variant('s',getpass.getuser()),
                             'password': GLib.Variant('s',secrets.token_hex(16))})
if not Secret.password_store_sync(schema,{},Secret.COLLECTION_DEFAULT,
        "GNOME Remote Desktop RDP credentials",entry.print_(True),None):
    raise SystemExit("RDP keyring write failed")
PY
fi
LC_ALL=C grdctl status --show-credentials 2>/dev/null | grep -Eq 'Password:[[:space:]]+[^ (]'
grdctl rdp disable-view-only
systemctl --user enable --now ventuno-display-mode.service
grdctl rdp enable
systemctl --user enable --now gnome-remote-desktop.service
# Only update these two GDM fields. Keep a local backup and leave the current session running.
sudo /usr/bin/python3 -I - "$USER" <<'PY'
from pathlib import Path
import re,sys,shutil
p=Path('/etc/gdm3/custom.conf')
text=p.read_text()
section=re.search(r'(?ms)^\[daemon\][^\n]*\n(.*?)(?=^\[|\Z)',text)
if not section: raise SystemExit("Missing GDM daemon section")
body=re.sub(r'(?m)^[ \t]*(AutomaticLoginEnable|AutomaticLogin)[ \t]*=.*\n?', '',section[1])
new=text[:section.start(1)]+'AutomaticLoginEnable=True\nAutomaticLogin='+sys.argv[1]+'\n'+body+text[section.end(1):]
backup=p.with_suffix('.conf.before-ventuno')
if not backup.exists(): shutil.copy2(p,backup)
p.write_text(new)
PY
