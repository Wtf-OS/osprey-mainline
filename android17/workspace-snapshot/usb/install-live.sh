#!/system/bin/sh
set -eu
stage=/data/local/tmp/osprey-gps-usb
[ -s "$stage/system/framework/services.jar" ]
[ -s "$stage/system/vendor/bin/hw/android.hardware.gnss-service.osprey" ]
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
find "$stage/system" -type f | while IFS= read -r source; do
    target=${source#"$stage"}
    mkdir -p "$(dirname "$target")"
    cp "$source" "$target"
    chmod 0644 "$target"
    chown 0:0 "$target"
    restorecon "$target"
done
chmod 0755 /vendor/bin/hw/android.hardware.gnss-service.osprey
chown radio:radio /dev/wwan0qmi0
chmod 0660 /dev/wwan0qmi0
sync
