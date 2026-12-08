#!/bin/bash
# Push SET, install it, reboot, settle, then measure. Run from Git Bash:
#   bash async-convert/run-set.sh SET LABEL "spot shade" [trace]
set -u
set_name=$1 label=$2 modes=$3 extra=${4:-}
A="/c/Users/mrtol/AppData/Local/Android/Sdk/platform-tools/adb.exe"
S=ZY2223C9DZ
W=C:/Users/mrtol/AndroidStudioProjects/osprey/android17-port/diagnostics/20261125-scrcpy
export MSYS_NO_PATHCONV=1
cd /c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/diagnostics/20261125-scrcpy
"$A" -s $S root >/dev/null; sleep 3; timeout 60 "$A" -s $S wait-for-device
"$A" -s $S shell "mkdir -p /data/local/tmp/osprey-codec2/$set_name"
"$A" -s $S push $W/async-convert/$set_name/libv4l2_codec2_common.so $W/async-convert/$set_name/libv4l2_codec2_components.so \
    $W/async-convert/$set_name/libv4l2_codec2_v4l2.so $W/async-convert/$set_name/SHA256SUMS \
    /data/local/tmp/osprey-codec2/$set_name/ >/dev/null
"$A" -s $S push $W/async-convert/install-codec2.sh /data/local/tmp/osprey-codec2/ >/dev/null
"$A" -s $S shell sh /data/local/tmp/osprey-codec2/install-codec2.sh $set_name > /dev/null 2>&1
"$A" -s $S shell "cd /vendor/lib/venus-codec2 && sha256sum -c /data/local/tmp/osprey-codec2/$set_name/SHA256SUMS" | tr -d '' | tee /dev/stderr | grep -c ': OK$' | grep -qx 3 || { echo "install of $set_name not verified"; exit 1; }
"$A" -s $S reboot
sleep 25
timeout 200 "$A" -s $S wait-for-device
for _ in $(seq 1 40); do
    [ "$("$A" -s $S shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break
    sleep 5
done
"$A" -s $S root >/dev/null; sleep 4; timeout 60 "$A" -s $S wait-for-device
sleep 60
"$A" -s $S shell 'input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard'
sleep 3
for mode in $modes; do
    timeout 170 python measure-touch.py "$label-$mode" $mode $extra 2>&1 | grep -E '^saved|Exception'
    python analyze-touch.py "$label-$mode" 2>&1 | grep -E 'host_total|frames_after|pts_to_output|convert |venus|input_to_pts'
done
"$A" -s $S shell 'logcat -d -b crash | grep -c "c2-service\|CANNOT LINK"; logcat -d | grep -c "blocked syscall"'
