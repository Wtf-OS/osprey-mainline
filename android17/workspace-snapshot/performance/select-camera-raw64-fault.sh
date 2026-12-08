#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
case "$1" in
fault) source=/data/local/tmp/raw64-timeout-worker; expected=a09522982a2b95b358ef0f5681502a14862b3a70bc34f282cd0ac21c71179096 ;;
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
