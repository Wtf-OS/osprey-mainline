#!/system/bin/sh
set -eu
[ "$(id -u)" = 0 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
src=/data/local/tmp/osprey-scrcpy-lib.so
dst=/vendor/lib/venus-codec2/libv4l2_codec2_components.so
disk=/dev/block/mmcblk0p41
before=3158e50c70850676a2b2f97e84de44bc0917495ae4808ecb05614b140eae7419
after=f81ab2b5790792f1114074dfa338562b3e64b7a11565ed7d88e61bc9f950a807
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
