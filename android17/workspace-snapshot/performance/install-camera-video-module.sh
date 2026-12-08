#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
[ "$(uname -r)" = 7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty ]
source=/data/local/tmp/s5k3m2-video-modes.ko
target=/vendor/lib/modules/s5k3m2.ko
[ -s "$source" ] && [ -s "$target" ]
[ -s /data/local/tmp/s5k3m2-before-video.ko ] || cp "$target" /data/local/tmp/s5k3m2-before-video.ko
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
cp "$source" "$target.new"
chmod 0644 "$target.new"
chown root:root "$target.new"
chcon u:object_r:vendor_file:s0 "$target.new"
mv "$target.new" "$target"
echo 'Validated aligned sensor module installed for the next boot.'
