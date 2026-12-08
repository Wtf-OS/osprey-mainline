#!/system/bin/sh
set -eu
[ "$(id -u)" = 0 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
src=/data/local/tmp/osprey-scrcpy-lib.so
dst=/vendor/lib/venus-codec2/libv4l2_codec2_common.so
disk=/dev/block/mmcblk0p41
before=5b36d3402ced28e0e44c7a1bbaed702ae1af899f2a58c78bcc118635537a7d09
after=742829a216e3886e362d4a441296f7af0359e44dbab0a59b4d8bb4a21ea64ac3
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
