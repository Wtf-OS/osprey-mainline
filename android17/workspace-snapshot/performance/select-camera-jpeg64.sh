#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
case "$1" in cpu|arm64) ;; *) exit 2 ;; esac
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
if [ "$1" = cpu ]; then
 sha256sum /vendor/bin/libcamera/jpeg64_worker | grep -q '^15bc0e67f973575d815821fc91048ad519307d0a328b15d4d603ea9be6aa7cdb '
 mv /vendor/bin/libcamera/jpeg64_worker /vendor/bin/libcamera/jpeg64_worker.disabled
else
 sha256sum /vendor/bin/libcamera/jpeg64_worker.disabled | grep -q '^15bc0e67f973575d815821fc91048ad519307d0a328b15d4d603ea9be6aa7cdb '
 mv /vendor/bin/libcamera/jpeg64_worker.disabled /vendor/bin/libcamera/jpeg64_worker
fi
