#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
[ "$(id -u)" = 0 ]
sha256sum /system/build.prop | grep -q '^2e8cdc3e8837079d30b1b8d95a34d90df914d96c61fecafd19a64bcc8fc826a8 '
sha256sum /data/local/tmp/codec2-property-payload/system-build.prop | grep -q '^b9682239cdf750e1e069a8cfaa05cf71e86ec850af8bfb5e46b5566ab2c06c31 '
sha256sum /vendor/build.prop | grep -q '^b9f92b59044b8e841a5d4f660a28a507eab0bffd5e1c03c22771afb48832c07d '
sha256sum /data/local/tmp/codec2-property-payload/vendor-build.prop | grep -q '^a57a89172d0b625fd6fd12bc429437ce2717ec743302ea86d656c1a80bda5aa5 '
sha256sum /vendor/etc/init/android.hardware.media.c2-service-v4l2.rc | grep -q '^bdbcbda80d028b1fc77c709287880580f952ed91035350dd25f04d4aa67d50c4 '
sha256sum /data/local/tmp/codec2-property-payload/codec2.rc | grep -q '^be49533bddf254ba380479cbd893ea3539f969f86a535f7ef521bf2ac3594b65 '
mkdir -p /data/local/tmp/codec2-property-before-a17
chmod 0700 /data/local/tmp/codec2-property-before-a17
cp /system/build.prop /data/local/tmp/codec2-property-before-a17/system-build.prop
cp /vendor/build.prop /data/local/tmp/codec2-property-before-a17/vendor-build.prop
cp /vendor/etc/init/android.hardware.media.c2-service-v4l2.rc /data/local/tmp/codec2-property-before-a17/codec2.rc
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/codec2-property-before-a17/system-build.prop /system/build.prop
  restorecon /system/build.prop
  cp /data/local/tmp/codec2-property-before-a17/vendor-build.prop /vendor/build.prop
  restorecon /vendor/build.prop
  cp /data/local/tmp/codec2-property-before-a17/codec2.rc /vendor/etc/init/android.hardware.media.c2-service-v4l2.rc
  restorecon /vendor/etc/init/android.hardware.media.c2-service-v4l2.rc
 fi
 sync
 mount -o remount,ro / || status=1
 exit "$status"
}
trap cleanup EXIT
cp /data/local/tmp/codec2-property-payload/system-build.prop /system/build.prop
chmod 0644 /system/build.prop
restorecon /system/build.prop
cp /data/local/tmp/codec2-property-payload/vendor-build.prop /vendor/build.prop
chmod 0644 /vendor/build.prop
restorecon /vendor/build.prop
cp /data/local/tmp/codec2-property-payload/codec2.rc /vendor/etc/init/android.hardware.media.c2-service-v4l2.rc
chmod 0644 /vendor/etc/init/android.hardware.media.c2-service-v4l2.rc
restorecon /vendor/etc/init/android.hardware.media.c2-service-v4l2.rc
sha256sum /system/build.prop | grep -q '^b9682239cdf750e1e069a8cfaa05cf71e86ec850af8bfb5e46b5566ab2c06c31 '
sha256sum /vendor/build.prop | grep -q '^a57a89172d0b625fd6fd12bc429437ce2717ec743302ea86d656c1a80bda5aa5 '
sha256sum /vendor/etc/init/android.hardware.media.c2-service-v4l2.rc | grep -q '^be49533bddf254ba380479cbd893ea3539f969f86a535f7ef521bf2ac3594b65 '
complete=1
