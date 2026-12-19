#!/bin/bash
set -euo pipefail
conf=/etc/ventuno-direct
ap=vqfpv0
for n in {1..30};do [[ ! -e /sys/class/net/wlp3s0/phy80211 ]] || break;sleep 1;done
phy=$(basename "$(readlink -f /sys/class/net/wlp3s0/phy80211)")
[[ $phy == phy* && ! -e /sys/class/net/$ap ]] || exit 1
if ip route show 10.77.42.0/24 |grep -q .; then echo "Subnet in use"; exit 1; fi
# Give the regular station priority when the home network is available.
for n in {1..10};do ip -4 addr show wlp3s0 |grep -q 'inet ' && break; sleep 1;done
nft -f "$conf/ventuno-direct.nft"
cleanup(){
    trap - EXIT TERM INT
    if [[ -n ${dhcp:-} ]];then kill "$dhcp" 2>/dev/null || true;fi
    if [[ -n ${radio:-} ]];then kill "$radio" 2>/dev/null || true;fi
    iw dev "$ap" del 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 0' TERM INT
iw phy "$phy" interface add "$ap" type __ap addr "$(cat "$conf/address")"
ip address add 10.77.42.1/24 dev "$ap"
ip link set "$ap" up
hostapd "$conf/hostapd.conf" &
radio=$!
dnsmasq --conf-file=/dev/null --keep-in-foreground --port=0 --interface="$ap" --except-interface=lo \
  --bind-interfaces --dhcp-authoritative --dhcp-range=10.77.42.20,10.77.42.60,255.255.255.0,1h \
  --dhcp-option=3 --dhcp-option=6 --leasefile-ro --log-facility=- &
dhcp=$!
wait -n "$radio" "$dhcp" || true
exit 1
