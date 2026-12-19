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
case "$(sha256sum "$dir/fpv.py" | cut -d' ' -f1)" in
    b9f1a211bf92ef86890b40bec9a3adb79c14594747db6969884fabdde07159b6) trace=install ;;
    af4a2aa6b5f13c0c0b247a1b7f325e099b12f0d1be77464ca573731f6d976d3c) trace=keep ;;
    *) echo "Unknown FPV version. Existing code preserved." >&2; exit 1 ;;
esac
if [[ -n $(ss -Htn state established 'sport = :8742') ]] ||
    journalctl --user -b -u ventuno-fpv -o cat --no-pager | grep -E 'session (opened|closed)' | tail -1 | grep -q 'opened'; then
    echo "Disconnect the phone controller first." >&2; exit 1
fi
if [[ $trace == install ]];then
    for target in "$dir/drive_trace.py" "$units/ventuno-drive-trace.service"; do
        [[ ! -e $target ]] || { echo "Already exists: $target" >&2; exit 1; }
    done
else
    cmp "$here/fpv/drive_trace.py" "$dir/drive_trace.py"
    cmp "$here/fpv/ventuno-drive-trace.service" "$units/ventuno-drive-trace.service"
fi
backup="$dir/previous/fpv-before-direct.py"
[[ ! -e $backup ]] || { echo "Backup exists. Check the installed version." >&2; exit 1; }
bash "$here/direct/install.sh"
install -Dm600 "$dir/fpv.py" "$backup"
if [[ $trace == install ]];then
    install -m600 "$here/fpv/drive_trace.py" "$dir/"
    install -m600 "$here/fpv/ventuno-drive-trace.service" "$units/"
fi
systemctl --user daemon-reload
systemctl --user enable --now ventuno-drive-trace.service
for i in {1..30}; do [[ ! -S $XDG_RUNTIME_DIR/ventuno-trace.sock ]] || break; sleep .1; done
test -S "$XDG_RUNTIME_DIR/ventuno-trace.sock"
install -m600 "$here/fpv/fpv.py" "$dir/fpv.py.new"
mv "$dir/fpv.py.new" "$dir/fpv.py"
systemctl --user restart ventuno-fpv
for i in {1..30}; do ss -H -ltn 'sport = :8742' | grep -q '10.77.42.1:8742' && [[ -n $(ss -H -lun 'sport = :8743') ]] && break; sleep 1; done
bash "$here/restore.sh" --verify
