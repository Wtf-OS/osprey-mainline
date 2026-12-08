#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
cd /data/local/tmp/camera-destination-map-runtime
sha256sum -c payload.sha256
am force-stop com.android.camera2
setprop ctl.stop vendor.camera-provider-2-4
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'set +e; sync; mount -o remount,ro /; result=$?; setprop ctl.start vendor.camera-provider-2-4; exit "$result"' EXIT
for name in libminigbm_gralloc.so libminigbm_gralloc_msm.so; do
    dest=/vendor/lib/$name
    [ -f "$dest.before-destination-map" ] || ln "$dest" "$dest.before-destination-map"
    cp "$name" "$dest.new"
    chmod 0644 "$dest.new"
    chown 0:0 "$dest.new"
    chcon u:object_r:same_process_hal_file:s0 "$dest.new"
    mv "$dest.new" "$dest"
    restorecon "$dest"
done
