#!/sbin/sh
set -e
grep -q ' /system_root ' /proc/mounts || mount -t ext4 /dev/block/bootdevice/by-name/system /system_root
target=/system_root/system/bin/surfaceflinger
[ -f "$target" ]
cp /tmp/surfaceflinger.texture2d "$target"
chown 0:2000 "$target"
chmod 0755 "$target"
chcon u:object_r:surfaceflinger_exec:s0 "$target"
echo 'c0c6c330bcde4a2ae7f1c9bfb58d7821a08c21747c3601afe0585687ceebc1af  /system_root/system/bin/surfaceflinger' | sha256sum -c -
sync
