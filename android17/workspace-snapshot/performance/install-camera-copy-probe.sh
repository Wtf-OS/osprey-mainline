#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
[ -s /data/local/tmp/camera-copy-probe.yaml ]
am force-stop com.android.camera2
setprop ctl.stop vendor.camera-provider-2-4
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /; setprop ctl.start vendor.camera-provider-2-4' EXIT
cp /data/local/tmp/camera-copy-probe.yaml /vendor/etc/libcamera/configuration.yaml.new
chmod 0644 /vendor/etc/libcamera/configuration.yaml.new
chown 0:0 /vendor/etc/libcamera/configuration.yaml.new
chcon u:object_r:vendor_configs_file:s0 /vendor/etc/libcamera/configuration.yaml.new
mv /vendor/etc/libcamera/configuration.yaml.new /vendor/etc/libcamera/configuration.yaml
restorecon /vendor/etc/libcamera/configuration.yaml
