#!/usr/bin/env bash
# Upgrade only the known dual-encoder profile. Do not touch calibration or networking.
set -Eeuo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
car="$HOME/ArduinoApps/ventuno-q-rc-car"
dir="$HOME/ventuno-q-rc-car/data/fpv-boot"
sketch="$car/sketch/sketch.ino"
trace="$dir/drive_trace.py"
die(){ echo "$*" >&2; exit 1; }
[[ $# == 1 && $1 == --motors-disconnected && $EUID != 0 ]] || die "Disconnect drive and servo power first. Run as desktop user with --motors-disconnected."
if cmp -s "$here/car/sketch/sketch.ino" "$sketch" && cmp -s "$here/fpv/drive_trace.py" "$trace"; then
    exec bash "$here/restore.sh" --verify
fi
firmware=$(sha256sum "$sketch" | cut -d' ' -f1)
recorder=$(sha256sum "$trace" | cut -d' ' -f1)
case "$firmware:$recorder" in
    ea8a66d9af32e5e0dce8ea1320f897f9d8e875f58c3f499476eb08456d5a3e84:cac738e91f2ccb5c4d1af79154ad1bb0d772355d8124e09b4ee771fb50bd6b90) ;; # 1.0.5/6
    6f9b56c0a30f4e14ae7252befd38cda1567aad221362f976bbd72e3dc05aa8fe:853a044ad9df18718eaff0dd656d5cee0d992fdc5d30ef15c0bd13c60a142407) ;; # 1.0.7
    f2de266b1d4126dd268a148e0d62f7fec8ea760345d6b4cb7e1d5073f507ee0c:853a044ad9df18718eaff0dd656d5cee0d992fdc5d30ef15c0bd13c60a142407) ;; # 1.0.8
    *) die "Unknown car firmware or recorder" ;;
esac
[[ -z $(ss -Hnt state established '( sport = :8742 or sport = :8765 )') ]] || die "Disconnect controllers first"
if journalctl --user -b -u ventuno-fpv --no-pager -o cat | grep -E 'session (opened|closed)' | tail -1 | grep -q opened; then
    die "Disconnect phone first"
fi
backup=$(mktemp -d "$dir/previous-wheels.XXXXXXXX")
cp -p "$sketch" "$trace" "$backup/"
echo "Backup $backup"
watch=ventuno-wheel-watch.service
rollback(){
    trap - ERR
    set +e
    systemctl --user stop ventuno-fpv ventuno-drive-trace
    cp -p "$backup/sketch.ino" "$sketch"
    cp -p "$backup/drive_trace.py" "$trace"
    arduino-app-cli app restart "$car" && systemctl --user start ventuno-drive-trace ventuno-fpv
    if [[ $legacy == yes ]]; then systemctl --user enable --now "$watch"; fi
    die "Upgrade failed. Check original app and services before use."
}
legacy=no
if systemctl --user is-enabled --quiet "$watch" 2>/dev/null; then
    legacy=yes
    systemctl --user disable --now "$watch"
fi
trap rollback ERR
systemctl --user stop ventuno-fpv ventuno-drive-trace
install -m600 "$here/car/sketch/sketch.ino" "$sketch"
install -m600 "$here/fpv/drive_trace.py" "$trace"
arduino-app-cli app restart "$car"
since=$(date +%s%3N)
fresh_sample(){
    tail -100 "$HOME/.local/state/ventuno-fpv/drive.jsonl" | awk -F'"utc_ms":' -v t="$since" '/"event":"wheel_command"/ && ($2+0)>t {seen=1} END {exit !seen}'
}
systemctl --user start ventuno-drive-trace ventuno-fpv
for i in {1..30}; do
    if fresh_sample; then break; fi
    sleep 1
done
fresh_sample
bash "$here/restore.sh" --verify
