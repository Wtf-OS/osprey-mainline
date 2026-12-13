#!/sbin/sh
set -e
export LD_LIBRARY_PATH=/data/graphics-libs:/system/lib:/system/lib/bootstrap:/vendor/lib
IPT=/system/bin/iptables
cleanup() {
    "$IPT" -D OUTPUT -o lo -p udp --dport 51337 -m quota2 ! --quota 128 --name codexProbe -j RETURN
}
"$IPT" -I OUTPUT -o lo -p udp --dport 51337 -m quota2 ! --quota 128 --name codexProbe -j RETURN
trap cleanup EXIT
/data/strict-runtime/quota-alert-test
LD_LIBRARY_PATH=/sbin /sbin/toybox cat /proc/net/xt_quota/codexProbe
