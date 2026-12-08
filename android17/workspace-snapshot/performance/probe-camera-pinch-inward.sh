#!/system/bin/sh
set -eu
grep -qx 'Synaptics S2726BR_T' /sys/class/input/event3/device/name
device=/dev/input/event3
cleanup() {
    sendevent "$device" 3 47 0
    sendevent "$device" 3 57 -1
    sendevent "$device" 3 47 1
    sendevent "$device" 3 57 -1
    sendevent "$device" 1 330 0
    sendevent "$device" 0 0 0
}
trap cleanup EXIT
sendevent "$device" 1 330 1
sendevent "$device" 3 47 0
sendevent "$device" 3 57 10000
sendevent "$device" 3 53 140
sendevent "$device" 3 54 600
sendevent "$device" 3 58 30
sendevent "$device" 3 48 4
sendevent "$device" 3 47 1
sendevent "$device" 3 57 10001
sendevent "$device" 3 53 580
sendevent "$device" 3 54 600
sendevent "$device" 3 58 30
sendevent "$device" 3 48 4
sendevent "$device" 0 0 0
sleep 0.1
for offset in 120 100 80 60 40 20 0; do
    sendevent "$device" 3 47 0
    sendevent "$device" 3 53 "$((280 - offset))"
    sendevent "$device" 3 47 1
    sendevent "$device" 3 53 "$((440 + offset))"
    sendevent "$device" 0 0 0
    sleep 0.05
done
