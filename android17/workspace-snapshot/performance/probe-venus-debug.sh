#!/system/bin/sh
set -u
debug=/sys/kernel/debug/dynamic_debug/control
[ -w "$debug" ] || exit 1
echo 'module venus_core +p' > "$debug"
echo 'module venus_enc +p' > "$debug"
trap 'echo "module venus_core -p" > "$debug"; echo "module venus_enc -p" > "$debug"' EXIT
/data/local/tmp/probe-venus-encode /dev/video3 /data/local/tmp/venus-30-frames.h264
result=$?
dmesg | tail -n 100
exit "$result"
