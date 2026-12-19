#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
dir="$HOME/ventuno-q-rc-car/data/fpv-boot"
units="$HOME/.config/systemd/user"
if [[ $# != 1 || $1 != --motors-disconnected || $EUID == 0 ]];then
    echo "Run as the desktop user with drive power disconnected: bash setup/ventuno/enable-trace.sh --motors-disconnected" >&2
    exit 1
fi
if cmp -s "$here/fpv/fpv.py" "$dir/fpv.py" && cmp -s "$here/fpv/drive_trace.py" "$dir/drive_trace.py" &&
    cmp -s "$here/fpv/ventuno-drive-trace.service" "$units/ventuno-drive-trace.service"; then
    exec bash "$here/restore.sh" --verify
fi
[[ $(sha256sum "$dir/fpv.py" | cut -d' ' -f1) == b9f1a211bf92ef86890b40bec9a3adb79c14594747db6969884fabdde07159b6 ]] ||
    { echo "Unknown FPV version. Existing code preserved." >&2; exit 1; }
if [[ -n $(ss -Htn state established 'sport = :8742') ]] ||
    journalctl --user -b -u ventuno-fpv -o cat --no-pager | grep -E 'session (opened|closed)' | tail -1 | grep -q 'opened'; then
    echo "Disconnect the phone controller first." >&2; exit 1
fi
for target in "$dir/drive_trace.py" "$units/ventuno-drive-trace.service" "$dir/previous/fpv-before-trace.py"; do
    [[ ! -e $target ]] || { echo "Already exists: $target" >&2; exit 1; }
done
install -Dm600 "$dir/fpv.py" "$dir/previous/fpv-before-trace.py"
install -m600 "$here/fpv/drive_trace.py" "$dir/"
install -m600 "$here/fpv/ventuno-drive-trace.service" "$units/"
systemctl --user daemon-reload
systemctl --user enable --now ventuno-drive-trace.service
for i in {1..30}; do [[ ! -S $XDG_RUNTIME_DIR/ventuno-trace.sock ]] || break; sleep .1; done
test -S "$XDG_RUNTIME_DIR/ventuno-trace.sock"
install -m600 "$here/fpv/fpv.py" "$dir/fpv.py.new"
mv "$dir/fpv.py.new" "$dir/fpv.py"
systemctl --user restart ventuno-fpv
for i in {1..30}; do [[ -z $(ss -H -ltn 'sport = :8742') ]] || break; sleep 1; done
bash "$here/restore.sh" --verify
