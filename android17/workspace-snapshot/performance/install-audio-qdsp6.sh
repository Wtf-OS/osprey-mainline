#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
grep -qx PARTNAME=boot /sys/class/block/mmcblk0p31/uevent
cd /data/local/tmp/audio-qdsp6-stage
sha256sum -c SHA256SUMS
[ "$(sha256sum /dev/block/mmcblk0p31 | cut -d ' ' -f 1)" = 72d09ec06868a6151d4d6cd5df76279529e4c1aefc8ab838a3b4f58c2ef8659b ]
[ "$(sha256sum /data/local/tmp/audio-qdsp6-before.tar | cut -d ' ' -f 1)" = 3a84446a3e190f0a488156c00a9075db4c730caea5c21d86ff6d20dd040875ba ]
[ "$(sha256sum /init.osprey.rc | cut -d ' ' -f 1)" = 5ae69a9a301c81649f33bd24d45a1fe4d03e632e804ae75cd32780f2ac07a422 ]
[ "$(sha256sum /vendor/bin/osprey-hardware.sh | cut -d ' ' -f 1)" = 69708254764f6c1d83e1576b14572ebf60078cedc49e866f578cec6cb3c60372 ]
[ "$(sha256sum /vendor/etc/init/osprey-modem.rc | cut -d ' ' -f 1)" = 1f20a309d49527ea477e2015fda8c76357baa264d0e8aec2cd8b1bdf7ebd5836 ]
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
finish() {
    status=$?
    trap - EXIT
    if [ "$status" -ne 0 ]; then
        if ! tar -xf /data/local/tmp/audio-qdsp6-before.tar -C /; then
            echo 'ROLLBACK FILE RESTORE FAILED: use the saved recovery archive' >&2
        fi
        if ! cp rollback-modem.rc /vendor/etc/init/osprey-modem.rc; then
            echo 'ROLLBACK MODEM INIT RESTORE FAILED' >&2
        fi
        if ! dd if=rollback-boot.img of=/dev/block/mmcblk0p31 bs=1048576; then
            echo 'ROLLBACK BOOT RESTORE FAILED: restore boot through recovery' >&2
        fi
    fi
    sync
    mount -o remount,ro /
    setprop ctl.start vendor.audio-hal
    setprop ctl.start audioserver
    exit "$status"
}
trap finish EXIT
setprop ctl.stop audioserver
setprop ctl.stop vendor.audio-hal
for file in modules/*.ko; do
    dest=/vendor/lib/modules/${file##*/}
    cp "$file" "$dest.new"
    chmod 0644 "$dest.new"
    chown 0:0 "$dest.new"
    chcon u:object_r:vendor_file:s0 "$dest.new"
    mv "$dest.new" "$dest"
    cmp "$file" "$dest"
done
for file in init.osprey.rc osprey-hardware.sh audio.primary.mainline.so osprey-modem.rc; do
    case "$file" in
        init.osprey.rc) dest=/init.osprey.rc; label=rootfs; mode=0644 ;;
        osprey-hardware.sh) dest=/vendor/bin/osprey-hardware.sh; label=vendor_file; mode=0755 ;;
        audio.primary.mainline.so) dest=/vendor/lib/hw/audio.primary.mainline.so; label=vendor_file; mode=0644 ;;
        osprey-modem.rc) dest=/vendor/etc/init/osprey-modem.rc; label=vendor_configs_file; mode=0644 ;;
    esac
    cp "$file" "$dest.new"
    chmod "$mode" "$dest.new"
    chown 0:0 "$dest.new"
    chcon "u:object_r:$label:s0" "$dest.new"
    mv "$dest.new" "$dest"
    cmp "$file" "$dest"
done
dd if=boot.img of=/dev/block/mmcblk0p31 bs=1048576
sync
cmp boot.img /dev/block/mmcblk0p31
echo 'QDSP6 kernel, modules, init and HAL installed; reboot required'
