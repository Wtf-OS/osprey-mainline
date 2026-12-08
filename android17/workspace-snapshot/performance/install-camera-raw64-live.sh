#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
sha256sum /vendor/lib/libcamera.so | grep -q '^a8debf941641396df5494a39891e73fe12a8607145e31e908b1c75e0eba893db '
sha256sum /data/local/tmp/libcamera-raw64-live.so | grep -q '^a2b037dae7ad2439cb44c38e6005edf6146e774582304f7178f7e39eebe4f9c7 '
sha256sum /data/local/tmp/raw64_worker | grep -q '^a69ea745331e8f3f827e28a8a4526c6b421423738faa6b201c1db8d50f2da569 '
[ ! -e /vendor/bin/libcamera/raw64_worker ]
cp /vendor/lib/libcamera.so /data/local/tmp/libcamera-before-raw64-live.so
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/libcamera-before-raw64-live.so /vendor/lib/libcamera.so
  chmod 0644 /vendor/lib/libcamera.so
  restorecon /vendor/lib/libcamera.so
  rm -f /vendor/bin/libcamera/raw64_worker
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
cp /data/local/tmp/raw64_worker /vendor/bin/libcamera/raw64_worker
chmod 0755 /vendor/bin/libcamera/raw64_worker
chown 0:0 /vendor/bin/libcamera/raw64_worker
chcon u:object_r:vendor_osprey_ipa_exec:s0 /vendor/bin/libcamera/raw64_worker
cp /data/local/tmp/libcamera-raw64-live.so /vendor/lib/libcamera.so.new
chmod 0644 /vendor/lib/libcamera.so.new
chown 0:0 /vendor/lib/libcamera.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/libcamera.so.new
mv /vendor/lib/libcamera.so.new /vendor/lib/libcamera.so
restorecon /vendor/lib/libcamera.so
sha256sum /vendor/lib/libcamera.so | grep -q '^a2b037dae7ad2439cb44c38e6005edf6146e774582304f7178f7e39eebe4f9c7 '
sha256sum /vendor/bin/libcamera/raw64_worker | grep -q '^a69ea745331e8f3f827e28a8a4526c6b421423738faa6b201c1db8d50f2da569 '
complete=1
