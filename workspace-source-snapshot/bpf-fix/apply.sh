#!/sbin/sh
set -e
grep -q ' /system_root ' /proc/mounts || mount -t ext4 /dev/block/bootdevice/by-name/system /system_root
target=/system_root/system/apex/com.android.tethering.capex
[ -f "$target" ]
cp /tmp/com.android.tethering.capex "$target"
chown 0:0 "$target"
chmod 0644 "$target"
chcon u:object_r:system_file:s0 "$target"
echo '1e4c0efb6baf10fa8a576bd8da1aedd3746aded5b837968d10d43036385b6071  /system_root/system/apex/com.android.tethering.capex' | sha256sum -c -
sync
