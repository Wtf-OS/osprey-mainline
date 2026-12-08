#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
sha256sum /vendor/lib/hw/libcamera-hal.so | grep -q '^8f45e7ffae275d5b4734c855d27e4ff2d1f57d13bc735e0cd122454bc2d764ec '
sha256sum /data/local/tmp/libcamera-hal-jpeg-marker-neon.so | grep -q '^6d53e84fd6dc521a42c0a8e1c82945e4627aa87e5121f1cfdd1a0eb915e1bb5a '
cp /vendor/lib/hw/libcamera-hal.so /data/local/tmp/libcamera-hal-before-jpeg-marker-neon.so
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
    status=$?
    set +e
    if [ "$complete" != 1 ]; then
        cp /data/local/tmp/libcamera-hal-before-jpeg-marker-neon.so /vendor/lib/hw/libcamera-hal.so
        chmod 0644 /vendor/lib/hw/libcamera-hal.so
        restorecon /vendor/lib/hw/libcamera-hal.so
    fi
    sync
    mount -o remount,ro / || status=1
    start vendor.camera-provider-2-4
    start cameraserver
    exit "$status"
}
trap cleanup EXIT
stop cameraserver
stop vendor.camera-provider-2-4
getprop init.svc.cameraserver | grep -qx stopped
getprop init.svc.vendor.camera-provider-2-4 | grep -qx stopped
cp /data/local/tmp/libcamera-hal-jpeg-marker-neon.so /vendor/lib/hw/libcamera-hal.so.new
chmod 0644 /vendor/lib/hw/libcamera-hal.so.new
chown 0:0 /vendor/lib/hw/libcamera-hal.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/hw/libcamera-hal.so.new
mv /vendor/lib/hw/libcamera-hal.so.new /vendor/lib/hw/libcamera-hal.so
restorecon /vendor/lib/hw/libcamera-hal.so
sha256sum /vendor/lib/hw/libcamera-hal.so | grep -q '^6d53e84fd6dc521a42c0a8e1c82945e4627aa87e5121f1cfdd1a0eb915e1bb5a '
complete=1
