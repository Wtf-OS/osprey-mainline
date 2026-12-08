#!/system/bin/sh
# Swap the minigbm libraries and msm.ko on the read-only system partition.
# Usage (as root): sh install.sh new|orig
#   new  - install the cached-encoder-source build from /data/local/tmp/osprey-cached/new
#   orig - restore the originals from /data/local/tmp/osprey-cached/orig
# Every file is checked by SHA-256 before and after copying; any failure restores the
# previous files. A reboot is needed afterwards (msm.ko and gralloc are loaded at boot).
set -eu
[ "$(id -u)" = 0 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
mode=$1
disk=/dev/block/mmcblk0p41
stage=/data/local/tmp/osprey-cached

sha_new_gralloc=cc73e5a87310e7c3988758ea9119889e5619726d66945276afc90f2556e9d799
sha_new_msm_gralloc=dd9e10d7771e1e17acf265e9ec3be1684754e98baac7e289e90d2e28ffbe744d
sha_new_ko=ffc96992a5c96349133689a7d806dd03ed81c135fad435bb6aa223c45cf153a3
sha_orig_gralloc=3605e30f1d96fc408fe96d33e4c18a70a6b07ebde3267a23364904b08ee2bcf6
sha_orig_msm_gralloc=013393d9b3f161024bd38af0db04f3a9b7b284a462c8a20420b350366063881a
sha_orig_ko=5d7c8a8f78331c682d19080351060f17affeb0e544d3f1feaa987a0b7a429609
# Debug-logging build of the same change; replaceable.
sha_prev_gralloc=228462fe966b8b6beee16cefa4e249d90a80f4b22a77eafaa86688583e638fae
sha_prev_msm_gralloc=f022365d80e8045c7d78d0bc536337ab084049cc233441efd5fac8878b7b32f5
sha_prev_ko=ffc96992a5c96349133689a7d806dd03ed81c135fad435bb6aa223c45cf153a3

case "$mode" in
new) other=orig ;;
orig) other=new ;;
*) echo "usage: $0 new|orig" >&2; exit 2 ;;
esac

file_sha256() { sha256sum "$1" | cut -d ' ' -f1; }
want() { eval "echo \$sha_$1_$2"; }

# name destination label
set -- \
    gralloc /vendor/lib/libminigbm_gralloc.so u:object_r:same_process_hal_file:s0 \
    msm_gralloc /vendor/lib/libminigbm_gralloc_msm.so u:object_r:same_process_hal_file:s0 \
    ko /vendor/lib/modules/msm.ko u:object_r:vendor_file:s0

check() {
    while [ $# -gt 0 ]; do
        name=$1 dst=$2
        shift 3
        current=$(file_sha256 "$dst")
        if [ "$current" = "$(want "$mode" "$name")" ]; then
            echo "already $mode: $dst"
        else
            [ "$current" = "$(want "$other" "$name")" ] || [ "$current" = "$(want prev "$name")" ] ||
                { echo "unexpected $dst $current" >&2; exit 1; }
        fi
        [ "$(file_sha256 "$stage/$mode/$(basename "$dst")")" = "$(want "$mode" "$name")" ]
        [ ! -e "$dst.osprey-new" ] && [ ! -e "$dst.osprey-old" ]
    done
}
check "$@"
[ "$(blockdev --getro "$disk")" = 1 ]
grep -q '^/dev/root / ext4 ro,' /proc/mounts

installed=false
cleanup() {
    status=$?
    trap - EXIT
    for dst in /vendor/lib/libminigbm_gralloc.so /vendor/lib/libminigbm_gralloc_msm.so \
               /vendor/lib/modules/msm.ko; do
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
    mount -o remount,ro / || echo 'Root remount will be restored by reboot.'
    blockdev --setro "$disk" || status=1
    exit "$status"
}
trap cleanup EXIT
blockdev --setrw "$disk"
mount -o remount,rw /
args="$*"
while [ $# -gt 0 ]; do
    name=$1 dst=$2 label=$3
    shift 3
    src=$stage/$mode/$(basename "$dst")
    ln "$dst" "$dst.osprey-old"
    cp "$src" "$dst.osprey-new"
    chmod 0644 "$dst.osprey-new"
    chown 0:0 "$dst.osprey-new"
    chcon "$label" "$dst.osprey-new"
    [ "$(file_sha256 "$dst.osprey-new")" = "$(want "$mode" "$name")" ]
done
set -- $args
while [ $# -gt 0 ]; do
    mv "$2.osprey-new" "$2"
    shift 3
done
installed=true
set -- $args
while [ $# -gt 0 ]; do
    [ "$(file_sha256 "$2")" = "$(want "$mode" "$1")" ]
    ls -lZ "$2"
    shift 3
done
echo "installed $mode; reboot to load"
