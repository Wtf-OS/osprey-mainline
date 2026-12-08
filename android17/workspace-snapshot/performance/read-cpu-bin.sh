#!/system/bin/sh
set -eu
fuse=/sys/bus/nvmem/devices/qfprom0/nvmem
[ -r "$fuse" ] || { echo 'qfprom requires root and CONFIG_NVMEM_SYSFS=y' >&2; exit 1; }
# Follow the donor MSM8916 clock driver's get_speed_bin_b(), not CPR PVS decoding.
word1=$(od -An -tx4 -j4 -N4 "$fuse" | tr -d ' \n')
word2=$(od -An -tx4 -j12 -N4 "$fuse" | tr -d ' \n')
for word in "$word1" "$word2"; do
    [ "${#word}" = 8 ] || exit 1
    case "$word" in *[!0-9a-fA-F]*) exit 1;; esac
done
version=$(((0x$word1 >> 18) & 3))
bin=$(((0x$word1 >> 23) & 3))
if [ "$version" != 0 ] || [ "$bin" = 0 ]; then
    bin=$(((0x$word2 >> 2) & 7))
fi
printf 'CPU speed bin: %d\nClock table version: %d\n' "$bin" "$version"
cat /sys/devices/system/cpu/cpufreq/policy0/scaling_available_frequencies
