#!/system/bin/sh
set -eu
policy=/sys/devices/system/cpu/cpufreq/policy0
regulator=/sys/class/regulator/regulator.1
[ "$(cat "$regulator/name")" = osprey-cpu ]
governor=$(cat "$policy/scaling_governor")
[ "$governor" != userspace ]
trap 'echo "$governor" > "$policy/scaling_governor"' EXIT
echo userspace > "$policy/scaling_governor"
for frequency in 200000 998400 200000; do
    echo "$frequency" > "$policy/scaling_setspeed"
    sleep 1
    actual=$(cat "$policy/cpuinfo_cur_freq")
    voltage=$(cat "$regulator/microvolts")
    printf 'CPU: %s kHz, regulator: %s uV\n' "$actual" "$voltage"
    [ "$actual" = "$frequency" ]
    case "$frequency" in
        200000) [ "$voltage" = 1150000 ];;
        998400) [ "$voltage" = 1162500 ];;
    esac
    cat /sys/kernel/debug/regmap/0-01/registers | grep -e '1740:' -e '1741:'
done
