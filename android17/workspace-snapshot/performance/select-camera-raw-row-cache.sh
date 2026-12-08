#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
case "$1" in
cached) source=/data/local/tmp/raw64_worker-row-cache; expected=e9fd8e67a5f6ce8e73ffd4074edf34cd2b374b3d412ea69d70c596f340313c78 ;;
original) source=/data/local/tmp/raw64_worker-before-row-cache; expected=a69ea745331e8f3f827e28a8a4526c6b421423738faa6b201c1db8d50f2da569 ;;
*) exit 2 ;;
esac
sha256sum "$source" | grep -q "^$expected "
current=$(sha256sum /vendor/bin/libcamera/raw64_worker | cut -d " " -f1)
case "$current" in a69ea745331e8f3f827e28a8a4526c6b421423738faa6b201c1db8d50f2da569|e9fd8e67a5f6ce8e73ffd4074edf34cd2b374b3d412ea69d70c596f340313c78) ;; *) exit 3 ;; esac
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
