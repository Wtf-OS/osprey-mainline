#!/system/bin/sh
set -eu
[ "$(id -u)" = 0 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
src=/data/local/tmp/bluetooth-le-feature/android.hardware.bluetooth_le.xml
dst=/vendor/etc/permissions/android.hardware.bluetooth_le.xml
expected=845f59a4e13fbdda3b48c30a3a0510db45a261af15f31d4925c939dc48d8e3e0
[ ! -e "$dst" ] && [ ! -L "$dst" ] && [ ! -e "$dst.new" ]
[ "$(sha256sum "$src" | cut -d ' ' -f1)" = "$expected" ]
[ "$(blockdev --getro /dev/block/mmcblk0p41)" = 1 ]
grep -q '^/dev/root / ext4 ro,' /proc/mounts
complete=0
cleanup() {
    status=$?
    trap - EXIT
    set +e
    if [ "$complete" != 1 ]; then
        rm -f "$dst.new" "$dst"
    fi
    sync
    mount -o remount,ro / || status=1
    blockdev --setro /dev/block/mmcblk0p41 || status=1
    exit "$status"
}
trap cleanup EXIT
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
cp "$src" "$dst.new"
chmod 0644 "$dst.new"
chown 0:0 "$dst.new"
chcon u:object_r:vendor_configs_file:s0 "$dst.new"
mv "$dst.new" "$dst"
restorecon "$dst"
[ "$(sha256sum "$dst" | cut -d ' ' -f1)" = "$expected" ]
ls -lZ "$dst"
complete=1
echo 'BLE declaration installed; restart required.'
