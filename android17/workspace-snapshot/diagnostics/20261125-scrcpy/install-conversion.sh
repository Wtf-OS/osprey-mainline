#!/system/bin/sh
set -eu
[ "$(id -u)" = 0 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
disk=/dev/block/mmcblk0p41
dir=/vendor/lib/venus-codec2
common="$dir/libv4l2_codec2_common.so"
components="$dir/libv4l2_codec2_components.so"
file_sha256() { sha256sum "$1" | cut -d ' ' -f1; }
[ "$(file_sha256 "$common")" = 41d227dccb1201675bbee2cbe5d02c3ac23f9b9c90b7e8e19ef95671910091c3 ]
[ "$(file_sha256 "$components")" = f81ab2b5790792f1114074dfa338562b3e64b7a11565ed7d88e61bc9f950a807 ]
[ "$(file_sha256 /data/local/tmp/osprey-fast-common.so)" = 5b36d3402ced28e0e44c7a1bbaed702ae1af899f2a58c78bcc118635537a7d09 ]
[ "$(file_sha256 /data/local/tmp/osprey-fast-components.so)" = 286f50140afaad32da51e4c16d1bd30526ed86d85db4ed24dadfa8a7942d6ae9 ]
[ "$(blockdev --getro "$disk")" = 1 ]
grep -q '^/dev/root / ext4 ro,' /proc/mounts
for dst in "$common" "$components"; do
    [ ! -e "$dst.osprey-new" ] && [ ! -L "$dst.osprey-new" ]
    [ ! -e "$dst.osprey-old" ] && [ ! -L "$dst.osprey-old" ]
done
installed=false
cleanup() {
    status=$?
    trap - EXIT
    for dst in "$common" "$components"; do
        if [ -f "$dst.osprey-old" ]; then
            if "$installed"; then
                rm -f "$dst.osprey-old" || status=1
            else
                mv -f "$dst.osprey-old" "$dst" || status=1
            fi
        fi
        rm -f "$dst.osprey-new" || status=1
    done
    sync
    mount -o remount,ro / || printf '%s\n' 'Root remount will be restored by reboot.'
    blockdev --setro "$disk" || status=1
    exit "$status"
}
trap cleanup EXIT
blockdev --setrw "$disk"
mount -o remount,rw /
for part in common components; do
    dst="$dir/libv4l2_codec2_$part.so"
    src="/data/local/tmp/osprey-fast-$part.so"
    ln "$dst" "$dst.osprey-old"
    cp "$src" "$dst.osprey-new"
    chmod 0644 "$dst.osprey-new"
    chown 0:0 "$dst.osprey-new"
    chcon u:object_r:vendor_file:s0 "$dst.osprey-new"
    [ "$(file_sha256 "$dst.osprey-new")" = "$(file_sha256 "$src")" ]
done
mv "$common.osprey-new" "$common"
mv "$components.osprey-new" "$components"
installed=true
