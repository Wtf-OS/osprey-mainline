#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
case "$1" in trial|restore) ;; *) exit 2;; esac
current=$(sha256sum /vendor/lib/libcamera.so | cut -d ' ' -f1)
[ "$current" = 62319ec52a608bc537e093a5eb86a6e3f2f367eff5b4fd3907c6c7bfb47be0bd ] || [ "$current" = bca8233071b9f6c92691f9626d21d1031900cce419f9b39496be4747c98d0d55 ]
if [ "$1" = trial ]; then src=/data/local/tmp/libcamera-current-phases.so; expected=bca8233071b9f6c92691f9626d21d1031900cce419f9b39496be4747c98d0d55; else src=/data/local/tmp/libcamera-before-current-phases.so; expected=62319ec52a608bc537e093a5eb86a6e3f2f367eff5b4fd3907c6c7bfb47be0bd; fi
[ "$(sha256sum "$src" | cut -d ' ' -f1)" = "$expected" ]
cp /vendor/lib/libcamera.so /data/local/tmp/libcamera-current-phases-transaction.so
current=$(sha256sum /vendor/lib/hw/libcamera-hal.so | cut -d ' ' -f1)
[ "$current" = 3849d15ed14f11bef781e32000d11906e9693f0b24969a9456e84c5537a9065d ] || [ "$current" = 5ee2eac2069e43d1257a84269154656a368b31c09b029304e87551b96d603e8b ]
if [ "$1" = trial ]; then src=/data/local/tmp/libcamera-hal-current-phases.so; expected=5ee2eac2069e43d1257a84269154656a368b31c09b029304e87551b96d603e8b; else src=/data/local/tmp/libcamera-hal-before-current-phases.so; expected=3849d15ed14f11bef781e32000d11906e9693f0b24969a9456e84c5537a9065d; fi
[ "$(sha256sum "$src" | cut -d ' ' -f1)" = "$expected" ]
cp /vendor/lib/hw/libcamera-hal.so /data/local/tmp/libcamera-hal-current-phases-transaction.so
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/libcamera-current-phases-transaction.so /vendor/lib/libcamera.so
  cp /data/local/tmp/libcamera-hal-current-phases-transaction.so /vendor/lib/hw/libcamera-hal.so
  chmod 0644 /vendor/lib/libcamera.so /vendor/lib/hw/libcamera-hal.so
  restorecon /vendor/lib/libcamera.so /vendor/lib/hw/libcamera-hal.so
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
if [ "$1" = trial ]; then src=/data/local/tmp/libcamera-current-phases.so; expected=bca8233071b9f6c92691f9626d21d1031900cce419f9b39496be4747c98d0d55; else src=/data/local/tmp/libcamera-before-current-phases.so; expected=62319ec52a608bc537e093a5eb86a6e3f2f367eff5b4fd3907c6c7bfb47be0bd; fi
cp "$src" /vendor/lib/libcamera.so.new
chmod 0644 /vendor/lib/libcamera.so.new
chown 0:0 /vendor/lib/libcamera.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/libcamera.so.new
mv /vendor/lib/libcamera.so.new /vendor/lib/libcamera.so
restorecon /vendor/lib/libcamera.so
[ "$(sha256sum /vendor/lib/libcamera.so | cut -d ' ' -f1)" = "$expected" ]
if [ "$1" = trial ]; then src=/data/local/tmp/libcamera-hal-current-phases.so; expected=5ee2eac2069e43d1257a84269154656a368b31c09b029304e87551b96d603e8b; else src=/data/local/tmp/libcamera-hal-before-current-phases.so; expected=3849d15ed14f11bef781e32000d11906e9693f0b24969a9456e84c5537a9065d; fi
cp "$src" /vendor/lib/hw/libcamera-hal.so.new
chmod 0644 /vendor/lib/hw/libcamera-hal.so.new
chown 0:0 /vendor/lib/hw/libcamera-hal.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/hw/libcamera-hal.so.new
mv /vendor/lib/hw/libcamera-hal.so.new /vendor/lib/hw/libcamera-hal.so
restorecon /vendor/lib/hw/libcamera-hal.so
[ "$(sha256sum /vendor/lib/hw/libcamera-hal.so | cut -d ' ' -f1)" = "$expected" ]
complete=1
