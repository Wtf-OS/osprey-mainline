#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
cp /vendor/etc/libcamera/configuration.yaml /data/local/tmp/camera-isp-before-no-copy.yaml
am force-stop com.android.camera2
setprop ctl.stop vendor.camera-provider-2-4
sleep 2
mount -o remount,rw /
trap 'sync; mount -o remount,ro /; setprop ctl.start vendor.camera-provider-2-4' EXIT
cp /data/local/tmp/camera-isp-no-input-copy.yaml /vendor/etc/libcamera/configuration.yaml.new
chmod 0644 /vendor/etc/libcamera/configuration.yaml.new
chown 0:0 /vendor/etc/libcamera/configuration.yaml.new
chcon u:object_r:vendor_file:s0 /vendor/etc/libcamera/configuration.yaml.new
mv /vendor/etc/libcamera/configuration.yaml.new /vendor/etc/libcamera/configuration.yaml
restorecon /vendor/etc/libcamera/configuration.yaml
