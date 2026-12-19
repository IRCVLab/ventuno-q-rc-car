#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID != 0 && -d /sys/class/net/wlp3s0 ]] || exit 1
if ! command -v iw >/dev/null || ! command -v hostapd >/dev/null || ! command -v dnsmasq >/dev/null; then
    sudo apt-get update
    sudo apt-get install -y --no-upgrade iw hostapd dnsmasq-base
fi
for tool in iw hostapd dnsmasq nft; do command -v "$tool" >/dev/null || { echo "Missing $tool"; exit 1; };done
if [[ -e /sys/class/net/vqfpv0 ]] && ! systemctl is-active --quiet ventuno-direct.service;then echo "vqfpv0 is in use";exit 1;fi
sudo nft -c -f ventuno-direct.nft
sudo install -Dm644 91-ventuno-input.rules /etc/udev/rules.d/91-ventuno-input.rules
sudo udevadm control --reload-rules
for h in /sys/bus/i2c/devices/12-0040/hwmon/hwmon*; do
    if [[ -f $h/name && $(cat "$h/name") == ina232 && -e $h/update_interval ]]; then
        echo 2 | sudo tee "$h/update_interval" >/dev/null
    fi
done
sudo /usr/bin/python3 -IB - "$(id -g)" <<'PY'
from pathlib import Path
import os, secrets, sys
gid=int(sys.argv[1])
os.umask(0o077)
dest=Path('/etc/ventuno-direct')
dest.mkdir(exist_ok=True)
os.chown(dest,0,gid)
dest.chmod(0o750)
config=dest/'hostapd.conf'
address=dest/'address'
if not config.exists():
    suffix=secrets.token_hex(5)
    addr='02:'+':'.join(suffix[i:i+2] for i in range(0,10,2))
    address.write_text(addr+'\n')
    ssid='VENTUNO-Q-'+suffix[-6:].upper()
else:
    import re
    ssid=next(line[5:] for line in config.read_text().splitlines() if line.startswith("ssid="))
    if not re.fullmatch('VENTUNO-Q-[A-F0-9]{6}',ssid) or not address.exists():
        raise SystemExit('Unknown AP config')
config.write_text(f"""interface=vqfpv0
driver=nl80211
ssid={ssid}
hw_mode=g
channel=6
beacon_int=100
ieee80211n=1
wmm_enabled=1
ap_isolate=1
auth_algs=1
wpa=0
max_num_sta=4
""")
for p in (address,config):
    os.chown(p,0,gid)
    p.chmod(0o640)
PY
sudo install -m600 ventuno-direct.nft /etc/ventuno-direct/
sudo install -Dm755 start.sh /usr/local/libexec/ventuno-direct
sudo install -m644 ventuno-direct.service /etc/systemd/system/
printf '[device-ventuno-fpv]\nmatch-device=interface-name:vqfpv0\nmanaged=0\n' |
    sudo tee /etc/NetworkManager/conf.d/91-ventuno-direct.conf >/dev/null
sudo nmcli general reload conf
sudo systemctl daemon-reload
sudo systemctl restart ventuno-direct.service
for n in {1..25};do
    if iw dev vqfpv0 info 2>/dev/null|grep -q 'ssid VENTUNO-Q-' && ss -H -lun 'sport = :67'|grep -q 'vqfpv0';then
        sudo systemctl enable ventuno-direct.service
        echo "Open local AP ready"
        exit 0
    fi
    sleep .4
done
echo 'Check ventuno-direct and DHCP' >&2
exit 1
