#!/system/bin/sh
set -eu
input keyevent KEYCODE_WAKEUP
wm dismiss-keyguard
logcat -c
trap 'logcat -d > /data/local/tmp/camera-ready-ab.log' EXIT
last_ready() {
    logcat -d -s CAM_OneCameraImpl2:I '*:S' > /data/local/tmp/camera-ready-lines.log
    sed -n '/Preview session ready after capture/p' /data/local/tmp/camera-ready-lines.log | tail -n 1
}
for shot in 1 2 3; do
    before=$(last_ready)
    echo "SHOT $shot $(date +%T)"
    input tap 360 1190
    count=0
    while :; do
        after=$(last_ready)
        if [ -n "$after" ] && [ "$after" != "$before" ]; then
            echo "$after"
            break
        fi
        count=$((count + 1))
        [ "$count" -lt 75 ] || { echo 'Capture did not become ready'; exit 1; }
        sleep 0.2
    done
    sleep 0.5
done
sleep 2
ls -lt /sdcard/Pictures/IMG_*.jpg | head -n 3
