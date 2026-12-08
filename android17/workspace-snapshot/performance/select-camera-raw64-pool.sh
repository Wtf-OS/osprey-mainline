#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
case "$1" in
fault) source=/data/local/tmp/raw64-video-pool-worker; expected=4f28c789aeea3da266b17ddf5d0baf9b17269acbd2a7d54709bce981e3c99fd5 ;;
good) source=/data/local/tmp/raw64_worker; expected=a69ea745331e8f3f827e28a8a4526c6b421423738faa6b201c1db8d50f2da569 ;;
*) exit 2 ;;
esac
sha256sum "$source" | grep -q "^$expected "
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
cp "$source" /vendor/bin/libcamera/raw64_worker.new
chmod 0755 /vendor/bin/libcamera/raw64_worker.new
chown 0:0 /vendor/bin/libcamera/raw64_worker.new
chcon u:object_r:vendor_osprey_raw64_exec:s0 /vendor/bin/libcamera/raw64_worker.new
mv /vendor/bin/libcamera/raw64_worker.new /vendor/bin/libcamera/raw64_worker
sha256sum /vendor/bin/libcamera/raw64_worker | grep -q "^$expected "
