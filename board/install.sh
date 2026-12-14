#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
dir="${XDG_DATA_HOME:-$HOME/.local/share}/ventuno-fpv"
sudo apt-get update
sudo apt-get install -y bluez openssl python3-venv python3-dbus python3-gi gir1.2-gstreamer-1.0 \
    gstreamer1.0-plugins-base gstreamer1.0-plugins-good
mkdir -p "$dir"
/usr/bin/python3 -m venv --system-site-packages "$dir/venv"
"$dir/venv/bin/python" -m pip install 'arduino-router-bridge==0.5.3'
sudo systemctl enable --now bluetooth
"$dir/venv/bin/python" -c 'import dbus, gi; from arduino.router_bridge import Bridge'
umask 077
mkdir -p "$dir/wifi"
if [ ! -s "$dir/wifi/wifi.crt" ] || [ ! -s "$dir/wifi/wifi.key" ]; then
    openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -sha256 -days 3650 -nodes \
        -subj '/CN=VENTUNO FPV' -keyout "$dir/wifi/wifi.key" -out "$dir/wifi/wifi.crt"
fi
if [ ! -s "$dir/wifi/wifi.token" ]; then
    openssl rand -hex 16 > "$dir/wifi/wifi.token"
fi
printf 'Start both links: "%s/venv/bin/python" "%s/fpv.py" --wifi "%s/wifi"\n' "$dir" "$root" "$dir"
printf 'Show the Wi-Fi key: "%s/venv/bin/python" "%s/fpv.py" --wifi "%s/wifi" --wifi-key\n' "$dir" "$root" "$dir"
