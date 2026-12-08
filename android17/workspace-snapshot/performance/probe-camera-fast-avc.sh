#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
target=/apex/com.android.media.swcodec/lib/libcodec2_soft_avcenc.so
source=/data/local/tmp/libcodec2_soft_avcenc-fast.so
[ -s "$target" ] && [ -s "$source" ]
am force-stop com.android.camera2
chmod 0644 "$source"
chown system:system "$source"
chcon u:object_r:system_lib_file:s0 "$source"
setprop ctl.stop media.swcodec
sleep 2
if ! mount --bind "$source" "$target"; then
    setprop ctl.start media.swcodec
    exit 1
fi
setprop ctl.start media.swcodec
echo 'Fast AVC bound in RAM; reboot restores the original signed APEX.'
