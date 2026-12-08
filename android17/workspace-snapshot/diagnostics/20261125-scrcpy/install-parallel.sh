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
[ "$(file_sha256 "$common")" = 742829a216e3886e362d4a441296f7af0359e44dbab0a59b4d8bb4a21ea64ac3 ]
[ "$(file_sha256 "$components")" = 286f50140afaad32da51e4c16d1bd30526ed86d85db4ed24dadfa8a7942d6ae9 ]
[ "$(file_sha256 /data/local/tmp/osprey-fast-common.so)" = d6efc747672126826af1322b3c89aadf878471e68d956b9306cde155d870a563 ]
[ "$(file_sha256 /data/local/tmp/osprey-fast-components.so)" = 6b375bf8e7b6dab1efa425c243562b1d0f9d0ad214af1cce7156f4bff8c18ac0 ]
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
