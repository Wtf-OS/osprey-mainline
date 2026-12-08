#!/system/bin/sh
set -eu
[ "$(id -u)" = 0 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
src=/data/local/tmp/osprey-scrcpy-lib.so
dst=/vendor/lib/venus-codec2/libv4l2_codec2_v4l2.so
disk=/dev/block/mmcblk0p41
before=e48072ccc53356778c5711a328461f94e6b09c25c8e63463036d0d5962d7a450
after=3083a89bcd375cba691df9e47debcda6b8cd2430ddc22d211b6227b37cc5322a
[ "$(sha256sum "$dst" | cut -d ' ' -f1)" = "$before" ]
[ "$(sha256sum "$src" | cut -d ' ' -f1)" = "$after" ]
[ ! -e "$dst.scrcpy-new" ] && [ ! -L "$dst.scrcpy-new" ]
[ "$(blockdev --getro "$disk")" = 1 ]
grep -q '^/dev/root / ext4 ro,' /proc/mounts
cleanup() {
    status=$?
    trap - EXIT
    rm -f "$dst.scrcpy-new" || status=1
    sync
    mount -o remount,ro / || status=1
    blockdev --setro "$disk" || status=1
    exit "$status"
}
trap cleanup EXIT
blockdev --setrw "$disk"
mount -o remount,rw /
cp "$src" "$dst.scrcpy-new"
chmod 0644 "$dst.scrcpy-new"
chown 0:0 "$dst.scrcpy-new"
chcon u:object_r:vendor_file:s0 "$dst.scrcpy-new"
[ "$(sha256sum "$dst.scrcpy-new" | cut -d ' ' -f1)" = "$after" ]
mv "$dst.scrcpy-new" "$dst"
