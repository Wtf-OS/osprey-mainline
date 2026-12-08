#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
sha256sum /data/local/tmp/libcamera-before-raw64-live.so | grep -q '^a8debf941641396df5494a39891e73fe12a8607145e31e908b1c75e0eba893db '
sha256sum /vendor/lib/libcamera.so | grep -q '^a2b037dae7ad2439cb44c38e6005edf6146e774582304f7178f7e39eebe4f9c7 '
am force-stop com.android.camera2
stop cameraserver
stop vendor.camera-provider-2-4
getprop init.svc.cameraserver | grep -qx stopped
getprop init.svc.vendor.camera-provider-2-4 | grep -qx stopped
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /; start vendor.camera-provider-2-4; start cameraserver' EXIT
cp /data/local/tmp/libcamera-before-raw64-live.so /vendor/lib/libcamera.so
chmod 0644 /vendor/lib/libcamera.so
restorecon /vendor/lib/libcamera.so
rm -f /vendor/bin/libcamera/raw64_worker
sha256sum /vendor/lib/libcamera.so | grep -q '^a8debf941641396df5494a39891e73fe12a8607145e31e908b1c75e0eba893db '
