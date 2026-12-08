#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
base=8bed3749f1cbc4d45e2ba824360727e13f469f22023ef7c084002752be0f66de
trial=3849d15ed14f11bef781e32000d11906e9693f0b24969a9456e84c5537a9065d
case "$1" in
 overlap) src=/data/local/tmp/libcamera-hal-front-jpeg64.so; expected=$trial ;;
 serial) src=/data/local/tmp/libcamera-hal-before-front-jpeg64.so; expected=$base ;;
 *) exit 2 ;;
esac
current=$(sha256sum /vendor/lib/hw/libcamera-hal.so | cut -d ' ' -f1)
[ "$current" = "$base" ] || [ "$current" = "$trial" ]
[ "$(sha256sum "$src" | cut -d ' ' -f1)" = "$expected" ]
cp /vendor/lib/hw/libcamera-hal.so /data/local/tmp/libcamera-hal-front-transaction.so
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/libcamera-hal-front-transaction.so /vendor/lib/hw/libcamera-hal.so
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
[ "$(getprop init.svc.cameraserver)" = stopped ]
[ "$(getprop init.svc.vendor.camera-provider-2-4)" = stopped ]
cp "$src" /vendor/lib/hw/libcamera-hal.so.new
chmod 0644 /vendor/lib/hw/libcamera-hal.so.new
chown 0:0 /vendor/lib/hw/libcamera-hal.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/hw/libcamera-hal.so.new
mv /vendor/lib/hw/libcamera-hal.so.new /vendor/lib/hw/libcamera-hal.so
restorecon /vendor/lib/hw/libcamera-hal.so
[ "$(sha256sum /vendor/lib/hw/libcamera-hal.so | cut -d ' ' -f1)" = "$expected" ]
complete=1
