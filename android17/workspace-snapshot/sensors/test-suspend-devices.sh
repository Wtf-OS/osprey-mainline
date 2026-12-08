#!/system/bin/sh
set -eu
trap 'echo none > /sys/power/pm_test' EXIT
echo devices > /sys/power/pm_test
echo mem > /sys/power/state
