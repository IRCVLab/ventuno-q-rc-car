#!/usr/bin/env bash
# Installed as the graphical user, never as root. --stage is hardware independent.
set -Eeuo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
mirror="$root/windows/ventuno-mirror/board"
car="$HOME/ArduinoApps/ventuno-q-rc-car"
runtime="$HOME/ventuno-q-rc-car/data"
units="$HOME/.config/systemd/user"
wifi=wlp3s0
image=ghcr.io/arduino/app-bricks/python-apps-base:0.13.2
die(){ echo "ERROR $*" >&2; exit 1; }

stage(){
    local dest=$1
    [[ ! -e "$dest" ]] || die "Staging destination already exists"
    mkdir -p "$dest"/{car/{sketch,python},fpv-boot,units,libexec}
    install -m600 "$here/car/app.yaml" "$dest/car/"
    install -m600 "$here/car/sketch"/{sketch.ino,sketch.yaml,SteeringTable.h} "$dest/car/sketch/"
    install -m600 "$here/car/python"/{main.py,keyboard.html} "$dest/car/python/"
    install -m600 "$here/fpv"/{fpv,phone_pairing,rc_bridge,drive_trace,agent_control,relay_ai,alignment,align_vision}.py "$root/board"/{discovery,phone_policy}.py "$dest/fpv-boot/"
    install -m600 "$here/fpv/"*.service "$mirror/ventuno-display-mode.service" "$here/desktop/desktop-unlock.service" "$dest/units/"
    install -Dm600 "$here/fpv/ventuno-fpv.service.d/10-video-cache.conf" "$dest/units/ventuno-fpv.service.d/10-video-cache.conf"
    install -m700 "$mirror/ventuno-display-mode.py" "$here/desktop/desktop-unlock.py" "$dest/libexec/"
    /usr/bin/python3 -B - "$dest" <<'PY'
from pathlib import Path
import sys
for p in Path(sys.argv[1]).rglob("*.py"):
    compile(p.read_bytes(), str(p), "exec")
PY
}
check(){
    [[ $EUID -ne 0 && $(uname -m) == aarch64 ]] || die "Use the normal VENTUNO Q desktop account"
    for cmd in arduino-app-cli docker gsettings nmcli systemctl loginctl; do command -v "$cmd" >/dev/null || die "$cmd missing"; done
    [[ -x /usr/bin/chatgpt && -e /sys/class/net/$wifi ]] || die "Expected Codex desktop and wlp3s0"
    [[ -S /run/arduino-router.sock && -S /run/docker.sock ]] || die "Check Arduino Router and Docker"
    systemctl --user is-active --quiet gnome-session.target || die "Sign in to GNOME first"
    docker info >/dev/null
    profile=$(nmcli -g GENERAL.CONNECTION device show "$wifi")
    [[ -n $profile && $profile != -- ]] || die "Connect the board to Wi-Fi first"
    echo "VENTUNO Q desktop, Arduino Router, Docker and Wi-Fi ready"
    arduino-app-cli app ps
}
verify(){
    check
    for u in ventuno-drive-trace ventuno-fpv ventuno-fpv-pairing gnome-remote-desktop ventuno-display-mode desktop-unlock; do
        systemctl --user is-enabled --quiet "$u.service" && systemctl --user is-active --quiet "$u.service" || die "$u unavailable"
    done
    for u in arduino-app-cli arduino-router cam-server bluetooth avahi-daemon ventuno-rdp-local ventuno-direct; do
        systemctl is-active --quiet "$u.service" || die "$u unavailable"
    done
    [[ $(loginctl show-user "$USER" -p Linger --value) == yes ]] || die "Linger disabled"
    [[ $(gsettings get org.gnome.desktop.session idle-delay) == "uint32 0" ]] || die "GNOME idle"
    for power in ac battery; do
        [[ $(gsettings get org.gnome.settings-daemon.plugins.power sleep-inactive-$power-type) == "'nothing'" ]] || die "GNOME sleep"
    done
    [[ $(gsettings get org.gnome.desktop.remote-desktop.rdp view-only) == false ]] || die "RDP view-only"
    [[ $(gsettings get org.gnome.desktop.remote-desktop.rdp enable) == true ]] || die "RDP disabled"
    LC_ALL=C iwconfig "$wifi" 2>/dev/null | grep -q 'Power Management:off' || die "Wi-Fi power save is active"
    arduino-app-cli properties get default | grep -Fq "$car" || die "Arduino boot app missing"
    arduino-app-cli app ps | grep -E 'user:ventuno-q-rc-car[[:space:]]+running' >/dev/null || die "Arduino app stopped"
    docker inspect -f '{{.State.Running}}' ventuno-fpv-bridge | grep -qx true || die "RC bridge stopped"
    gst-inspect-1.0 qtiqmmfsrc >/dev/null 2>&1 || die "Missing qtiqmmfsrc"
    for port in 22 3389 8742 8765; do
        [[ -n $(ss -H -ltn "sport = :$port") ]] || die "TCP $port missing"
    done
    cmp -s "$here/direct/91-ventuno-input.rules" /etc/udev/rules.d/91-ventuno-input.rules || die "Missing INA232 rules"
    for h in /sys/bus/i2c/devices/12-0040/hwmon/hwmon*; do
        if [[ -f $h/name && $(cat "$h/name") == ina232 ]];then
            [[ $(cat "$h/update_interval") == 2 ]] || die "Check INA232 sampling interval"
        fi
    done
    systemctl is-enabled --quiet ventuno-direct.service || die "Direct Wi-Fi disabled"
    iw dev vqfpv0 info | grep -q 'ssid VENTUNO-Q-' || die "Missing vehicle network"
    grep -qx 'wpa=0' /etc/ventuno-direct/hostapd.conf || die "Expected open AP"
    ss -H -lun 'sport = :67' | grep -q 'vqfpv0' || die "Direct DHCP missing"
    ss -H -ltn 'sport = :8742' | grep -q '10.77.42.1:8742' || die "Direct controller unavailable"
    cmp -s "$here/direct/start.sh" /usr/local/libexec/ventuno-direct || die "Direct start script differs"
    cmp -s "$here/direct/ventuno-direct.service" /etc/systemd/system/ventuno-direct.service || die "Direct service differs"
    [[ -n $(ss -H -lun 'sport = :8743') ]] || die "UDP discovery missing"
    /usr/bin/python3 -IB "$HOME/.local/libexec/desktop-unlock.py" --status | grep -qx unlocked || die "Keyring is locked"
    compare_tree "$work/tree/car" "$car"
    compare_tree "$work/tree/fpv-boot" "$runtime/fpv-boot"
    compare_tree "$work/tree/units" "$units"
    compare_tree "$work/tree/libexec" "$HOME/.local/libexec"
    diff -q --strip-trailing-cr "$here/desktop/chatgpt.desktop" "$HOME/.config/autostart/chatgpt.desktop" || die "Codex autostart missing"
    grep -Eq '^[[:space:]]*AutomaticLoginEnable[[:space:]]*=[[:space:]]*[Tt]rue' /etc/gdm3/custom.conf || die "GDM autologin disabled"
    grep -Eq "^[[:space:]]*AutomaticLogin[[:space:]]*=[[:space:]]*$USER[[:space:]]*$" /etc/gdm3/custom.conf || die "Wrong GDM user"
    echo "PASS: matching car and FPV files, startup, remote input, Wi-Fi and ports. No drive command sent."
}
compare_tree(){
    local file rel
    while IFS= read -r -d '' file; do
        rel=$(realpath --relative-to="$1" "$file")
        diff -q --strip-trailing-cr "$file" "$2/$rel" || die "Different or missing: $2/$rel"
    done < <(find "$1" -type f -print0)
}
credentials(){
    local dir=$1
    mkdir -p "$dir"
    if [[ ! -e $dir/wifi.key && ! -e $dir/wifi.crt ]]; then
        openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -sha256 -days 3650 -nodes \
            -subj '/CN=VENTUNO FPV' -keyout "$dir/wifi.key" -out "$dir/wifi.crt"
    fi
    if [[ ! -e $dir/wifi.token ]]; then openssl rand -hex 16 > "$dir/wifi.token"; fi
    /usr/bin/python3 -B - "$dir" <<'PY'
import pathlib,ssl,sys
p=pathlib.Path(sys.argv[1])
ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(p/"wifi.crt",p/"wifi.key")
if len(bytes.fromhex((p/"wifi.token").read_text()))!=16: raise ValueError("Invalid Wi-Fi token")
PY
}
case "${1:-}" in
    --stage) [[ $# == 2 ]] || die "Pass an unused directory"; stage "$2";exit;;
    --check|--verify) ;;
    --install) [[ $# == 2 && $2 == --motors-disconnected ]] || die "Disconnect drive power and use --install --motors-disconnected";;
    *) die "Choose --check, --verify, --stage PATH or --install --motors-disconnected";;
esac
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
stage "$work/tree"
if [[ $1 == --verify ]]; then verify;exit;fi
check
if [[ $1 == --check ]]; then exit;fi
if [[ -f $units/ventuno-fpv.service ]] && bash "$here/restore.sh" --verify >/dev/null 2>&1; then echo "Already configured"; exit; fi
# Do not replace different firmware, calibration or hand-edited services on a used board.
for pair in "car:$car" "fpv-boot:$runtime/fpv-boot" "units:$units" "libexec:$HOME/.local/libexec"; do
    from=$(echo "$pair" | cut -d: -f1)
    to=$(echo "$pair" | cut -d: -f2-)
    while IFS= read -r -d '' file; do
        dst="$to/$(realpath --relative-to="$work/tree/$from" "$file")"
        if [[ -e $dst ]]; then diff -q --strip-trailing-cr "$file" "$dst" || die "Existing custom file: $dst";fi
    done < <(find "$work/tree/$from" -type f -print0)
done
if arduino-app-cli app ps | grep -E '[[:space:]](starting|running)[[:space:]]' | grep -vF 'user:ventuno-q-rc-car ' >/dev/null; then
    die "Another Arduino app is running"
fi
sudo -v
sudo apt-get update
sudo apt-get install -y python3-opencv python3-numpy python3-venv python3-gi python3-dbus python3-cryptography gir1.2-secret-1 \
    gir1.2-gstreamer-1.0 gstreamer1.0-tools gstreamer1.0-plugins-{base,good} gstreamer1.0-plugins-qcom-qmmfsrc \
    qcom-camera-server bluez openssl nftables wireless-tools gnome-remote-desktop avahi-daemon openssh-server zenity
gst-inspect-1.0 qtiqmmfsrc >/dev/null
docker image inspect "$image" >/dev/null 2>&1 || docker pull "$image"
mkdir -p "$runtime/fpv" "$runtime/fpv-boot" "$units" "$car" "$HOME/.local/libexec" "$HOME/.config/autostart"
if [[ ! -d $runtime/fpv/python ]]; then
    /usr/bin/python3 -m venv "$work/venv"
    "$work/venv/bin/python" -m pip install --no-deps --target "$work/bridge" arduino-router-bridge==0.5.3
    cp -r "$work/bridge" "$runtime/fpv/python"
fi
docker run --rm --network none --read-only -v "$runtime/fpv/python:/fpv/python:ro" -e PYTHONPATH=/fpv/python \
    --entrypoint /usr/local/bin/python "$image" -B -c 'from arduino.router_bridge import Bridge; import msgpack'
credentials "$runtime/fpv/wifi"
cp -r "$work/tree/car/." "$car/"
cp -r "$work/tree/fpv-boot/." "$runtime/fpv-boot/"
cp -r "$work/tree/units/." "$units/"
cp -r "$work/tree/libexec/." "$HOME/.local/libexec/"
install -m600 "$here/desktop/chatgpt.desktop" "$HOME/.config/autostart/"
sudo loginctl enable-linger "$USER"
sudo systemctl enable --now bluetooth avahi-daemon ssh cam-server
sudo nmcli connection modify "$profile" 802-11-wireless.powersave 2 connection.autoconnect yes
sudo iwconfig "$wifi" power off
bash "$here/direct/install.sh"
gsettings set org.gnome.desktop.session idle-delay 0
for power in ac battery;do gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-$power-type nothing; done
bash "$here/desktop/configure.sh"
arduino-app-cli app start "$car"
arduino-app-cli properties set default "$car"
systemctl --user enable --now ventuno-drive-trace.service ventuno-fpv.service ventuno-fpv-pairing.service
for i in {1..30}; do
    if ss -H -ltn 'sport = :8742' | grep -q '10.77.42.1:8742' && [[ -n $(ss -H -lun 'sport = :8743') ]];then break;fi
    sleep 2
done
verify
