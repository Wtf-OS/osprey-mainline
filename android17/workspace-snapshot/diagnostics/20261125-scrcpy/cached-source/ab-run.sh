#!/bin/bash
# A/B: measure spot + shade latency after a fresh boot with each library set, then leave "new".
# Run from Git Bash in the 20261125-scrcpy folder.
set -u
A="/c/Users/mrtol/AppData/Local/Android/Sdk/platform-tools/adb.exe"
S=ZY2223C9DZ
boot() {
    "$A" -s $S reboot
    sleep 25
    timeout 200 "$A" -s $S wait-for-device
    for _ in $(seq 1 40); do
        [ "$("$A" -s $S shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break
        sleep 5
    done
    "$A" -s $S root >/dev/null; sleep 4; timeout 60 "$A" -s $S wait-for-device
    sleep 60   # let post-boot work (dexopt, JIT, package scans) settle
    "$A" -s $S shell 'input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard'
    sleep 3
}
install() {
    "$A" -s $S root >/dev/null; sleep 4; timeout 60 "$A" -s $S wait-for-device
    "$A" -s $S shell "sh /data/local/tmp/osprey-cached/install.sh $1" | grep -E 'installed|already|unexpected'
}
for variant in "$@"; do
    install "$variant"
    boot
    "$A" -s $S shell 'sha256sum /vendor/lib/libminigbm_gralloc.so /vendor/lib/modules/msm.ko | cut -c1-16'
    for mode in spot shade; do
        label=AB-$variant-$mode
        timeout 150 python measure-touch.py "$label" $mode 2>&1 | grep -E '^saved'
        python analyze-touch.py "$label" | grep -E 'host_total|frames_after'
    done
done
