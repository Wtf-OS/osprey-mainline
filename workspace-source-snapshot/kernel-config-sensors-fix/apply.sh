#!/sbin/sh
set -e
echo '007dbad64d1e1233968ae760fb63f6e1431ea5c70c84cf144b632062f9068b2a  /tmp/boot.img.ikconfig' | sha256sum -c -
echo '0bdd2988ad6267fa5ad0885b3f5068e9992d6e42b22fae2066c7608becd04309  /tmp/sensors.msm8916.so.fixed' | sha256sum -c -
[ "$(wc -c < /tmp/boot.img.ikconfig)" -le 16777216 ]
grep -q ' /system_root ' /proc/mounts || mount -t ext4 /dev/block/bootdevice/by-name/system /system_root
target=/system_root/system/vendor/lib/hw/sensors.msm8916.so
[ -f "$target" ]
cp /tmp/sensors.msm8916.so.fixed "$target"
chown 0:0 "$target"
chmod 0644 "$target"
chcon u:object_r:vendor_file:s0 "$target"
echo '0bdd2988ad6267fa5ad0885b3f5068e9992d6e42b22fae2066c7608becd04309  /system_root/system/vendor/lib/hw/sensors.msm8916.so' | sha256sum -c -
dd if=/tmp/boot.img.ikconfig of=/dev/block/bootdevice/by-name/boot bs=4096
sync
