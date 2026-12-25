#!/usr/bin/env bash
# Upgrade only the known dual-encoder profile. Do not touch calibration or networking.
set -Eeuo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
car="$HOME/ArduinoApps/ventuno-q-rc-car"
dir="$HOME/ventuno-q-rc-car/data/fpv-boot"
sketch="$car/sketch/sketch.ino"
table="$car/sketch/SteeringTable.h"
trace="$dir/drive_trace.py"
page="$car/python/keyboard.html"
server="$car/python/main.py"
die(){ echo "$*" >&2; exit 1; }
[[ $# == 1 && $1 == --motors-disconnected && $EUID != 0 ]] || die "Disconnect drive and servo power first. Run as desktop user with --motors-disconnected."
fpv_modules=(fpv.py rc_bridge.py agent_control.py relay_ai.py alignment.py align_vision.py)
matching_fpv(){
    local file
    for file in "${fpv_modules[@]}"; do
        cmp -s "$here/fpv/$file" "$dir/$file" || return 1
    done
}
vision="$HOME/.local/share/ventuno-seg-v6/qnn/bin/python"
if [[ ! -x $vision ]]; then vision=/usr/bin/python3; fi
"$vision" -B -c 'import cv2, numpy' || die "Install python3-opencv and python3-numpy before upgrading."
if matching_fpv && cmp -s "$here/car/sketch/SteeringTable.h" "$table" && cmp -s "$here/car/python/main.py" "$server" && cmp -s "$here/car/python/keyboard.html" "$page" &&
   cmp -s "$here/car/sketch/sketch.ino" "$sketch" && cmp -s "$here/fpv/drive_trace.py" "$trace"; then
    exec bash "$here/restore.sh" --verify
fi
firmware=$(sha256sum "$sketch" | cut -d' ' -f1)
recorder=$(sha256sum "$trace" | cut -d' ' -f1)
if ! cmp -s "$here/car/python/main.py" "$server"; then
    [[ $(sha256sum "$server" | cut -d' ' -f1) == 3a78de8853a98bf70521d7a6d06b186ec74e890c527c1821c4c7aceae6fe4f9f || $(sha256sum "$server" | cut -d' ' -f1) == 354096a63a9b02558df57d1efae168216da70e5e35b672132f57e50663c0e1c8 ]] || die "Unknown keyboard server"
fi
if ! cmp -s "$here/car/python/keyboard.html" "$page"; then
    case "$(sha256sum "$page" | cut -d' ' -f1)" in
        8989b95f878a94751f0a1747c06dc9678a2bc5f782007df9362825f9fb360cbc) ;;
        9ae6908a5d51f46c9e61279ce31fde1e085c1c396f7f0609b03edf6a4e5ff012) ;;
        1aa606a3108eb405213d204803aa7042b8ac502814d8713ca7bf1de92db6f14e) ;;
        f64062c313a7b188a3998e8fd2a262360666258f8f8fd0bd53d03cfe35e21e9f) ;;
        *) die "Unknown keyboard page" ;;
    esac
fi
if [[ -e "$table" ]]; then
    cmp -s "$here/car/sketch/SteeringTable.h" "$table" || die "Unexpected steering table"
fi
case "$firmware:$recorder" in
    653d211dc31347272ba830de62bdc0f8e7f8ddd300a8ec52264a6dffa4b9db35:3bbb94cc2410b414e9d038eac9ce180cc814751d35353b67bfa3853159a1b3d7) ;; # 1.0.15
    b3bc05ef6d26126885d57781c3ab90b014c46c92345f83b09002ac07cf711da5:3bbb94cc2410b414e9d038eac9ce180cc814751d35353b67bfa3853159a1b3d7) ;; # alignment preview
    cff12948d53d16e861d84ee02fa8958b62bfd1997654a445dc221785db78a1f6:3bbb94cc2410b414e9d038eac9ce180cc814751d35353b67bfa3853159a1b3d7) ;; # 1.0.16
    0a1445ae428826dfefb36c0f28795f8e1bab005f7149a368f849c2b6ffed8d07:c404700f746a47559b848cbadffcd58cbc0788ebcedcbecfe83e197773e3989d) ;; # 1.0.14
    d5f90ebf6352215fabc67a50efab74fda1b062ba0da0a8e2bfdc1e56b49c5d48:c404700f746a47559b848cbadffcd58cbc0788ebcedcbecfe83e197773e3989d) ;; # 1.0.13
    ea8a66d9af32e5e0dce8ea1320f897f9d8e875f58c3f499476eb08456d5a3e84:cac738e91f2ccb5c4d1af79154ad1bb0d772355d8124e09b4ee771fb50bd6b90) ;; # 1.0.5/6
    6f9b56c0a30f4e14ae7252befd38cda1567aad221362f976bbd72e3dc05aa8fe:853a044ad9df18718eaff0dd656d5cee0d992fdc5d30ef15c0bd13c60a142407) ;; # 1.0.7
    f2de266b1d4126dd268a148e0d62f7fec8ea760345d6b4cb7e1d5073f507ee0c:853a044ad9df18718eaff0dd656d5cee0d992fdc5d30ef15c0bd13c60a142407) ;; # 1.0.8
    ba4c6f3c05a67fb60beb67f9d2e8a8fe61f839dae9bf5a94fe45c2503f03f422:03a4b7b8992f4a7820bf9bd86a70d367bb6c455eaa82c153b6dbea8f47a9f964) ;; # 1.0.9
    444df01ea312cbb2638c3feaf5eebca2b1c57be709af2380ad8a6559bf0559c7:03a4b7b8992f4a7820bf9bd86a70d367bb6c455eaa82c153b6dbea8f47a9f964) ;; # 1.0.10
    444df01ea312cbb2638c3feaf5eebca2b1c57be709af2380ad8a6559bf0559c7:c404700f746a47559b848cbadffcd58cbc0788ebcedcbecfe83e197773e3989d) ;; # 1.0.11
    4571aae1f777ab9c9991cac3318f59b3ded0488a7d9e82e4ccb7682efee425e7:c404700f746a47559b848cbadffcd58cbc0788ebcedcbecfe83e197773e3989d) ;; # 1.0.12
    *) die "Unknown car firmware or recorder" ;;
esac
[[ -z $(ss -Hnt state established '( sport = :8742 or sport = :8765 )') ]] || die "Disconnect controllers first"
if journalctl --user -b -u ventuno-fpv --no-pager -o cat | grep -E 'session (opened|closed)' | tail -1 | grep -q opened; then
    die "Disconnect phone first"
fi
backup=$(mktemp -d "$dir/previous-wheels.XXXXXXXX")
cp -p "$sketch" "$trace" "$page" "$server" "$backup/"
if [[ -e "$table" ]]; then cp -p "$table" "$backup/"; fi
for file in "${fpv_modules[@]}"; do
    if [[ -f "$dir/$file" ]]; then cp -p "$dir/$file" "$backup/"; fi
done
echo "Backup $backup"
watch=ventuno-wheel-watch.service
rollback(){
    trap - ERR
    set +e
    systemctl --user stop ventuno-fpv ventuno-drive-trace
    if [[ -f "$backup/SteeringTable.h" ]]; then
        cp -p "$backup/SteeringTable.h" "$table"
    else
        rm -f -- "$table"
    fi
    cp -p "$backup/main.py" "$server"
    cp -p "$backup/keyboard.html" "$page"
    cp -p "$backup/sketch.ino" "$sketch"
    cp -p "$backup/drive_trace.py" "$trace"
    for file in "${fpv_modules[@]}"; do
        if [[ -f "$backup/$file" ]]; then cp -p "$backup/$file" "$dir/"; fi
    done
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
install -m600 "$here/car/python/main.py" "$server"
install -m600 "$here/car/python/keyboard.html" "$page"
install -m600 "$here/car/sketch/SteeringTable.h" "$table"
install -m600 "$here/car/sketch/sketch.ino" "$sketch"
install -m600 "$here/fpv/drive_trace.py" "$trace"
for file in "${fpv_modules[@]}"; do install -m600 "$here/fpv/$file" "$dir/$file"; done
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
