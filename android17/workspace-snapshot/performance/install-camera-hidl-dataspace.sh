#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
[ -s /data/local/tmp/camera-hidl-dataspace.so ]
am force-stop com.android.camera2
setprop ctl.stop vendor.camera-provider-2-4
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /; setprop ctl.start vendor.camera-provider-2-4' EXIT
cp /data/local/tmp/camera-hidl-dataspace.so /vendor/lib/camera.device@3.3-impl.so.new
chmod 0644 /vendor/lib/camera.device@3.3-impl.so.new
chown 0:0 /vendor/lib/camera.device@3.3-impl.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/camera.device@3.3-impl.so.new
mv /vendor/lib/camera.device@3.3-impl.so.new /vendor/lib/camera.device@3.3-impl.so
restorecon /vendor/lib/camera.device@3.3-impl.so
