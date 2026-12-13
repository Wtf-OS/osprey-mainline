#!/sbin/sh
set -e
grep -q ' /system_root ' /proc/mounts || mount -t ext4 /dev/block/bootdevice/by-name/system /system_root
target=/system_root/system/vendor/etc/fstab.qcom
[ -f "$target" ]
cp /tmp/fstab.qcom.ext4 "$target"
chown 0:0 "$target"
chmod 0644 "$target"
chcon u:object_r:vendor_configs_file:s0 "$target"
echo 'eb08e30bae8b4087d9a9112b32da936242466358057de382c2aeb542cf9de737  /system_root/system/vendor/etc/fstab.qcom' | sha256sum -c -
sync
