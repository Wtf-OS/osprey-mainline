#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
sha256sum /vendor/lib/hw/libcamera-hal.so | grep -q '^6d53e84fd6dc521a42c0a8e1c82945e4627aa87e5121f1cfdd1a0eb915e1bb5a '
sha256sum /data/local/tmp/libcamera-hal-jpeg64.so | grep -q '^8bed3749f1cbc4d45e2ba824360727e13f469f22023ef7c084002752be0f66de '
sha256sum /data/local/tmp/jpeg64-worker | grep -q '^15bc0e67f973575d815821fc91048ad519307d0a328b15d4d603ea9be6aa7cdb '
[ ! -e /vendor/bin/libcamera/jpeg64_worker ]
cp /vendor/lib/hw/libcamera-hal.so /data/local/tmp/libcamera-hal-before-jpeg64.so
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/libcamera-hal-before-jpeg64.so /vendor/lib/hw/libcamera-hal.so
  chmod 0644 /vendor/lib/hw/libcamera-hal.so
  restorecon /vendor/lib/hw/libcamera-hal.so
  rm -f /vendor/bin/libcamera/jpeg64_worker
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
[ "$(getprop init.svc.cameraserver)" = stopped ]
[ "$(getprop init.svc.vendor.camera-provider-2-4)" = stopped ]
cp /data/local/tmp/jpeg64-worker /vendor/bin/libcamera/jpeg64_worker
chmod 0755 /vendor/bin/libcamera/jpeg64_worker
chown 0:0 /vendor/bin/libcamera/jpeg64_worker
chcon u:object_r:vendor_osprey_raw64_exec:s0 /vendor/bin/libcamera/jpeg64_worker
cp /data/local/tmp/libcamera-hal-jpeg64.so /vendor/lib/hw/libcamera-hal.so.new
chmod 0644 /vendor/lib/hw/libcamera-hal.so.new
chown 0:0 /vendor/lib/hw/libcamera-hal.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/hw/libcamera-hal.so.new
mv /vendor/lib/hw/libcamera-hal.so.new /vendor/lib/hw/libcamera-hal.so
restorecon /vendor/lib/hw/libcamera-hal.so
sha256sum /vendor/lib/hw/libcamera-hal.so | grep -q '^8bed3749f1cbc4d45e2ba824360727e13f469f22023ef7c084002752be0f66de '
complete=1
