#!/system/bin/sh
set -eu
policy=/sys/devices/system/cpu/cpufreq/policy0
regulator=
for candidate in /sys/class/regulator/regulator.*; do
    if [ "$(cat "$candidate/name")" = osprey-cpu ]; then
        regulator=$candidate
        break
    fi
done
[ -n "$regulator" ]
[ "$(cat "$regulator/name")" = osprey-cpu ]
governor=$(cat "$policy/scaling_governor")
[ "$governor" != userspace ]
trap 'echo "$governor" > "$policy/scaling_governor"; rm -f /data/local/tmp/cpu-clock-data' EXIT
dd if=/dev/zero of=/data/local/tmp/cpu-clock-data bs=1048576 count=8 2>/dev/null
echo userspace > "$policy/scaling_governor"
for frequency in 200000 998400 1209600 998400 1209600 200000; do
    echo "$frequency" > "$policy/scaling_setspeed"
    sleep 1
    actual=$(cat "$policy/cpuinfo_cur_freq")
    voltage=$(cat "$regulator/microvolts")
    printf 'CPU: %s kHz, regulator: %s uV\n' "$actual" "$voltage"
    [ "$actual" = "$frequency" ]
    case "$frequency" in
        200000) [ "$voltage" = 1150000 ];;
        *) [ "$voltage" = 1250000 ];;
    esac
    cat /sys/kernel/debug/regmap/0-01/registers | grep -e '1740:' -e '1741:'
    if [ "$frequency" != 200000 ]; then
        start=$(awk '{printf "%.0f", $1 * 1000}' /proc/uptime)
        for iteration in 1 2 3 4 5 6 7 8 9 10; do
            hash=$(taskset 1 sha256sum /data/local/tmp/cpu-clock-data)
            [ "${hash%% *}" = 2daeb1f36095b44b318410b3f4e8b5d989dcc7bb023d1426c492dab0a3053e74 ]
        done
        stop=$(awk '{printf "%.0f", $1 * 1000}' /proc/uptime)
        [ "$stop" -gt "$start" ]
        printf 'SHA256 80 MiB on CPU0: %s ms\n' "$((stop-start))"
        [ "$(cat "$policy/cpuinfo_cur_freq")" = "$frequency" ]
        cat /sys/class/thermal/thermal_zone0/temp
    fi
done
