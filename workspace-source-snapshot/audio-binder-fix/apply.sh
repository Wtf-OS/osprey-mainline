#!/sbin/sh
set -e
grep -q ' /system_root ' /proc/mounts || mount -t ext4 /dev/block/bootdevice/by-name/system /system_root
target=/system_root/system/vendor/bin/hw/android.hardware.audio.service
[ -f "$target" ]
cp /tmp/android.hardware.audio.service "$target"
chown 0:0 "$target"
chmod 0755 "$target"
chcon u:object_r:hal_audio_default_exec:s0 "$target"
sync
