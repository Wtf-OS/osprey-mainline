#!/system/bin/sh
# RTC deadline keeps this diagnostic independent of USB reconnect.
set -eu
alarm=/sys/class/rtc/rtc0/wakealarm
[ "$(id -u)" = 0 ]
[ -e "$alarm" ]
[ -z "$(cat "$alarm")" ] || { echo 'Existing RTC alarm; refusing to replace it'; exit 1; }
trap 'echo 0 > "$alarm"' EXIT
echo none > /sys/power/pm_test
echo +20 > "$alarm"
[ -n "$(cat "$alarm")" ]
echo "before: $(cat /proc/uptime)"
echo mem > /sys/power/state
echo "after: $(cat /proc/uptime)"
