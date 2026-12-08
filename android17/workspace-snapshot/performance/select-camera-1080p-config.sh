#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
case "$1" in
original) source=/data/local/tmp/camera-1080p-config-original.yaml; expected=f07df4ffa44f118cdc3051d9d50b9d317308b174612e66e3d37ece7ebfe4d5eb ;;
threads4) source=/data/local/tmp/camera-1080p-config-threads4.yaml; expected=997890151dfaf64097f20fd649fb1b73d85ee8e77590df134cf5d80f2c64f228 ;;
threads2) source=/data/local/tmp/camera-1080p-config-threads2.yaml; expected=5c4306f05b6e79713d20599c63bef4b24531c762e2595d6e926af57fa3c889cc ;;
*) exit 2 ;;
esac
current=$(sha256sum /vendor/etc/libcamera/configuration.yaml | cut -d ' ' -f1)
case "$current" in f07df4ffa44f118cdc3051d9d50b9d317308b174612e66e3d37ece7ebfe4d5eb|997890151dfaf64097f20fd649fb1b73d85ee8e77590df134cf5d80f2c64f228|5c4306f05b6e79713d20599c63bef4b24531c762e2595d6e926af57fa3c889cc) ;; *) exit 3 ;; esac
sha256sum "$source" | grep -q "^$expected "
cp /vendor/etc/libcamera/configuration.yaml /data/local/tmp/camera-1080p-config-transaction.yaml
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/camera-1080p-config-transaction.yaml /vendor/etc/libcamera/configuration.yaml
  chmod 0644 /vendor/etc/libcamera/configuration.yaml
  restorecon /vendor/etc/libcamera/configuration.yaml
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
cp "$source" /vendor/etc/libcamera/configuration.yaml
chmod 0644 /vendor/etc/libcamera/configuration.yaml
restorecon /vendor/etc/libcamera/configuration.yaml
sha256sum /vendor/etc/libcamera/configuration.yaml | grep -q "^$expected "
complete=1
