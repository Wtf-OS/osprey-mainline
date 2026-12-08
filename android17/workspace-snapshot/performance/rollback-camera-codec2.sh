#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
backup=/data/local/tmp/codec2-rollback
sha256sum -c "$backup/archive.sha256"
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
if [ -n "$(getprop init.svc.android-hardware-media-c2-v4l2-hal)" ]; then
    setprop ctl.stop android-hardware-media-c2-v4l2-hal
fi
while IFS= read -r path; do
    case "$path" in /vendor/lib/venus-codec2/*.so|/vendor/lib/modules/venus-enc.ko|/vendor/bin/hw/android.hardware.media.c2-service-v4l2|/vendor/etc/*) ;; *) exit 1;; esac
    case "$path" in *..*) exit 1;; esac
    rm -f "$path"
done < "$backup/new-paths.txt"
tar -xf "$backup/before.tar" -C /
while IFS= read -r path; do restorecon "/$path"; done < "$backup/existing-paths.txt"
echo 'Previous vendor files restored; reboot to discard the registered Codec2 service.'
