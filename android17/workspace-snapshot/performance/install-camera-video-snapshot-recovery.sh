#!/sbin/sh
set -eu
root=/tmp/osprey-system
runtime=/tmp/camera-runtime-preview
app=/data/app/~~IIuOKAzoAA8IWOk3-Ldaiw==/com.android.camera2-f4xBVMmU29FJaskyZExL8w==/base.apk
[ -x /sbin/twrp ]
[ -f "$root/system/vendor/lib/hw/libcamera-hal.so" ]
[ -f "$app" ]
[ -f /tmp/video-snapshot-Camera2.apk ]
tar -cf /tmp/camera-video-snapshot-before.tar -C "$root/system/vendor" lib/libcamera.so lib/libcamera-base.so lib/hw/libcamera-hal.so lib/libcamera/ipa/ipa_softisp.so lib/libcamera/ipa/ipa_softisp.so.sign bin/libcamera/softisp_ipa_proxy
mount -o remount,rw "$root"
trap 'sync; mount -o remount,ro "$root"' EXIT
for rel in lib/libcamera.so lib/libcamera-base.so lib/libcamera-hal.so lib/libcamera/ipa/ipa_softisp.so lib/libcamera/ipa/ipa_softisp.so.sign bin/libcamera/softisp_ipa_proxy; do
    dest="$root/system/vendor/$rel"
    [ "$rel" != lib/libcamera-hal.so ] || dest="$root/system/vendor/lib/hw/libcamera-hal.so"
    cp "$runtime/$rel" "$dest.new"
    chmod 0644 "$dest.new"
    [ "$rel" != bin/libcamera/softisp_ipa_proxy ] || chmod 0755 "$dest.new"
    chown 0:0 "$dest.new"
    chcon u:object_r:vendor_file:s0 "$dest.new"
    [ "$rel" != bin/libcamera/softisp_ipa_proxy ] || chcon u:object_r:vendor_osprey_ipa_exec:s0 "$dest.new"
    mv "$dest.new" "$dest"
done
for dest in "$root/system/product/app/Camera2/Camera2.apk" "$app"; do
    cp /tmp/video-snapshot-Camera2.apk "$dest.new"
    chmod 0644 "$dest.new"
    if [ "$dest" = "$app" ]; then
        chown 1000:1000 "$dest.new"
        chcon u:object_r:apk_data_file:s0 "$dest.new"
    else
        chown 0:0 "$dest.new"
        chcon u:object_r:system_file:s0 "$dest.new"
    fi
    mv "$dest.new" "$dest"
done
