#!/system/bin/sh
set -eu
[ "$(id -u)" = 0 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
src=/data/local/tmp/bluetooth-scan-response/com.android.bt.capex
dst=/system/apex/com.android.bt.capex
before=f9cf8017495501f84c9f528bbd5a807c363d370ea509db6f3a29ea0eb1ea3895
after=09af5c35df277917fc85233f903913513dc2cf4e457829cf95200afb6f696524
[ "$(sha256sum "$src" | cut -d ' ' -f1)" = "$after" ]
[ "$(sha256sum "$dst" | cut -d ' ' -f1)" = "$before" ]
[ ! -e "$dst.new" ] && [ ! -L "$dst.new" ]
[ "$(blockdev --getro /dev/block/mmcblk0p41)" = 1 ]
grep -q '^/dev/root / ext4 ro,' /proc/mounts
cleanup() {
    status=$?
    trap - EXIT
    set +e
    rm -f "$dst.new"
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
chcon u:object_r:system_file:s0 "$dst.new"
[ "$(sha256sum "$dst.new" | cut -d ' ' -f1)" = "$after" ]
mv "$dst.new" "$dst"
restorecon "$dst"
[ "$(sha256sum "$dst" | cut -d ' ' -f1)" = "$after" ]
echo 'Bluetooth scan update installed; reboot required.'
