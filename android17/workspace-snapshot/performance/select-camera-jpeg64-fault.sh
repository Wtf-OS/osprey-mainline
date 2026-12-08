#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
case "$1" in
fault) source=/data/local/tmp/jpeg64-timeout-worker; expected=d14215c8700f74b70c8f445a54a3e7388e2d3133be755ba9a20b35473f7ccb5e ;;
good) source=/data/local/tmp/jpeg64-worker; expected=15bc0e67f973575d815821fc91048ad519307d0a328b15d4d603ea9be6aa7cdb ;;
*) exit 2 ;;
esac
sha256sum "$source" | grep -q "^$expected "
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
cp "$source" /vendor/bin/libcamera/jpeg64_worker.new
chmod 0755 /vendor/bin/libcamera/jpeg64_worker.new
chown 0:0 /vendor/bin/libcamera/jpeg64_worker.new
chcon u:object_r:vendor_osprey_raw64_exec:s0 /vendor/bin/libcamera/jpeg64_worker.new
mv /vendor/bin/libcamera/jpeg64_worker.new /vendor/bin/libcamera/jpeg64_worker
sha256sum /vendor/bin/libcamera/jpeg64_worker | grep -q "^$expected "
