#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
base=62319ec52a608bc537e093a5eb86a6e3f2f367eff5b4fd3907c6c7bfb47be0bd
trial=51861a7b30bc4ec178ecd602148a8301d2c810fa1c9bbd544b7c5e1157ea9df9
case "$1" in
 overlap) src=/data/local/tmp/libcamera-luma-row-stream.so; expected=$trial ;;
 serial) src=/data/local/tmp/libcamera-before-current-phases.so; expected=$base ;;
 *) exit 2 ;;
esac
current=$(sha256sum /vendor/lib/libcamera.so | cut -d ' ' -f1)
[ "$current" = "$base" ] || [ "$current" = "$trial" ]
[ "$(sha256sum "$src" | cut -d ' ' -f1)" = "$expected" ]
cp /vendor/lib/libcamera.so /data/local/tmp/libcamera-luma-row-stream-transaction.so
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/libcamera-luma-row-stream-transaction.so /vendor/lib/libcamera.so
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
[ "$(getprop init.svc.cameraserver)" = stopped ]
[ "$(getprop init.svc.vendor.camera-provider-2-4)" = stopped ]
cp "$src" /vendor/lib/libcamera.so.new
chmod 0644 /vendor/lib/libcamera.so.new
chown 0:0 /vendor/lib/libcamera.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/libcamera.so.new
mv /vendor/lib/libcamera.so.new /vendor/lib/libcamera.so
restorecon /vendor/lib/libcamera.so
[ "$(sha256sum /vendor/lib/libcamera.so | cut -d ' ' -f1)" = "$expected" ]
complete=1
