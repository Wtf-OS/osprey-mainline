#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
cd /data/local/tmp/camera-runtime-preview
[ -f /data/local/tmp/camera-before-preview-runtime.tar ] || tar -cf /data/local/tmp/camera-before-preview-runtime.tar -C /vendor lib/libcamera.so lib/libcamera-base.so lib/hw/libcamera-hal.so lib/libcamera/ipa bin/libcamera/softisp_ipa_proxy
am force-stop com.android.camera2
setprop ctl.stop vendor.camera-provider-2-4
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /; setprop ctl.start vendor.camera-provider-2-4' EXIT
for rel in lib/libcamera.so lib/libcamera-base.so lib/libcamera-hal.so lib/libcamera/ipa/ipa_softisp.so lib/libcamera/ipa/ipa_softisp.so.sign bin/libcamera/softisp_ipa_proxy; do
    dest=/vendor/$rel
    [ "$rel" != lib/libcamera-hal.so ] || dest=/vendor/lib/hw/libcamera-hal.so
    cp "$rel" "$dest.new"
    chmod 0644 "$dest.new"
    [ "$rel" != bin/libcamera/softisp_ipa_proxy ] || chmod 0755 "$dest.new"
    chown 0:0 "$dest.new"
    chcon u:object_r:vendor_file:s0 "$dest.new"
    mv "$dest.new" "$dest"
    restorecon "$dest"
done
