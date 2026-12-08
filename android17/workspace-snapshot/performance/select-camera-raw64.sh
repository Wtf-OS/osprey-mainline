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
 sha256sum /vendor/bin/libcamera/raw64_worker | grep -q '^a69ea745331e8f3f827e28a8a4526c6b421423738faa6b201c1db8d50f2da569 '
 mv /vendor/bin/libcamera/raw64_worker /vendor/bin/libcamera/raw64_worker.disabled
else
 sha256sum /vendor/bin/libcamera/raw64_worker.disabled | grep -q '^a69ea745331e8f3f827e28a8a4526c6b421423738faa6b201c1db8d50f2da569 '
 mv /vendor/bin/libcamera/raw64_worker.disabled /vendor/bin/libcamera/raw64_worker
fi
