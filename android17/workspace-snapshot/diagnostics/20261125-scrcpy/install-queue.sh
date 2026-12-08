#!/system/bin/sh
set -eu
[ "$(id -u)" = 0 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
disk=/dev/block/mmcblk0p41
system=/system/lib/libsfplugin_ccodec.so
vendor=/vendor/lib/venus-codec2/libv4l2_codec2_components.so
v4l2=/vendor/lib/venus-codec2/libv4l2_codec2_v4l2.so
file_sha256() { sha256sum "$1" | cut -d ' ' -f1; }
[ "$(file_sha256 "$system")" = 38547e636232b99d748f632824eb57767e185c2750bade00d32318435c14469a ]
[ "$(file_sha256 "$vendor")" = d84b406c0f5680d151ac9271772c812079cfbdb03266e28a78909a3c3dae46ce ]
[ "$(file_sha256 "$v4l2")" = 3083a89bcd375cba691df9e47debcda6b8cd2430ddc22d211b6227b37cc5322a ]
[ "$(file_sha256 /data/local/tmp/osprey-queue-ccodec.so)" = "$1" ]
[ "$(file_sha256 /data/local/tmp/osprey-queue-components.so)" = "$2" ]
[ "$(file_sha256 /data/local/tmp/osprey-queue-v4l2.so)" = "$3" ]
[ "$(blockdev --getro "$disk")" = 1 ]
grep -q '^/dev/root / ext4 ro,' /proc/mounts
for dst in "$system" "$vendor" "$v4l2"; do
    [ ! -e "$dst.osprey-new" ] && [ ! -L "$dst.osprey-new" ]
    [ ! -e "$dst.osprey-old" ] && [ ! -L "$dst.osprey-old" ]
done
installed=false
cleanup() {
    status=$?
    trap - EXIT
    for dst in "$system" "$vendor" "$v4l2"; do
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
stage() {
    dst=$1 src=$2 label=$3
    ln "$dst" "$dst.osprey-old"
    cp "$src" "$dst.osprey-new"
    chmod 0644 "$dst.osprey-new"
    chown 0:0 "$dst.osprey-new"
    chcon "$label" "$dst.osprey-new"
    [ "$(file_sha256 "$dst.osprey-new")" = "$(file_sha256 "$src")" ]
}
trap cleanup EXIT
blockdev --setrw "$disk"
mount -o remount,rw /
stage "$system" /data/local/tmp/osprey-queue-ccodec.so u:object_r:system_lib_file:s0
stage "$vendor" /data/local/tmp/osprey-queue-components.so u:object_r:vendor_file:s0
stage "$v4l2" /data/local/tmp/osprey-queue-v4l2.so u:object_r:vendor_file:s0
mv "$system.osprey-new" "$system"
mv "$vendor.osprey-new" "$vendor"
mv "$v4l2.osprey-new" "$v4l2"
installed=true
