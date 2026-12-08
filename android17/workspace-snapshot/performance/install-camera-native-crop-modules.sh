#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
[ "$(uname -r)" = 7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty ]
for name in s5k3m2 s5k5e2; do
    [ -s /data/local/tmp/camera-native-crop-modules/$name.ko ]
done
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
for name in s5k3m2 s5k5e2; do
    target=/vendor/lib/modules/$name.ko
    cp /data/local/tmp/camera-native-crop-modules/$name.ko "$target.new"
    chmod 0644 "$target.new"
    chown root:root "$target.new"
    chcon u:object_r:vendor_file:s0 "$target.new"
    mv "$target.new" "$target"
done
