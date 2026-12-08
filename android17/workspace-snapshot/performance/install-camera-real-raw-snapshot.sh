#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
sha256sum /vendor/lib/libcamera.so | grep -q '^a8debf941641396df5494a39891e73fe12a8607145e31e908b1c75e0eba893db '
sha256sum /data/local/tmp/libcamera-real-raw-snapshot.so | grep -q '^eae457bab70c9be9dba152f233a012be9a400b484d1271924234998736932420 '
cp /vendor/lib/libcamera.so /data/local/tmp/libcamera-before-real-raw-snapshot.so
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
    status=$?
    set +e
    if [ "$complete" != 1 ]; then
        cp /data/local/tmp/libcamera-before-real-raw-snapshot.so /vendor/lib/libcamera.so
        chmod 0644 /vendor/lib/libcamera.so
        restorecon /vendor/lib/libcamera.so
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
cp /data/local/tmp/libcamera-real-raw-snapshot.so /vendor/lib/libcamera.so.new
chmod 0644 /vendor/lib/libcamera.so.new
chown 0:0 /vendor/lib/libcamera.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/libcamera.so.new
mv /vendor/lib/libcamera.so.new /vendor/lib/libcamera.so
restorecon /vendor/lib/libcamera.so
sha256sum /vendor/lib/libcamera.so | grep -q '^eae457bab70c9be9dba152f233a012be9a400b484d1271924234998736932420 '
complete=1
