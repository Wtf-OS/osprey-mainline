#!/system/bin/sh
# Swap the Venus Codec2 libraries on the system partition. Usage (root): sh install-codec2.sh SET
# /data/local/tmp/osprey-codec2/SET holds the three libraries and SHA256SUMS. The installed files
# must match a SHA256SUMS of some staged set, so only known builds are replaced. Reboot afterwards.
set -eu
[ "$(id -u)" = 0 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
set_name=$1
stage=/data/local/tmp/osprey-codec2
src=$stage/$set_name
dir=/vendor/lib/venus-codec2
disk=/dev/block/mmcblk0p41
libs="libv4l2_codec2_common.so libv4l2_codec2_components.so libv4l2_codec2_v4l2.so"
h() { sha256sum "$1" | cut -d' ' -f1; }
want() { grep " \*\{0,1\}\(.*/\)\{0,1\}$1\$" "$src/SHA256SUMS" | cut -d' ' -f1; }
for lib in $libs; do
    [ -n "$(want $lib)" ]
    [ "$(h $src/$lib)" = "$(want $lib)" ]
    cat $stage/*/SHA256SUMS | grep -q "^$(h $dir/$lib) " || { echo "unexpected $dir/$lib"; exit 1; }
    [ ! -e $dir/$lib.osprey-new ] && [ ! -e $dir/$lib.osprey-old ]
done
grep -q '^/dev/root / ext4 ro,' /proc/mounts
installed=false
cleanup() {
    status=$?
    trap - EXIT
    for lib in $libs; do
        if [ -f $dir/$lib.osprey-old ]; then
            if $installed; then rm -f $dir/$lib.osprey-old || status=1
            else mv -f $dir/$lib.osprey-old $dir/$lib || status=1; fi
        fi
        rm -f $dir/$lib.osprey-new || status=1
    done
    sync
    mount -o remount,ro / || echo 'Root remount will be restored by reboot.'
    blockdev --setro $disk || status=1
    exit $status
}
trap cleanup EXIT
blockdev --setrw $disk
mount -o remount,rw /
for lib in $libs; do
    ln $dir/$lib $dir/$lib.osprey-old
    cp $src/$lib $dir/$lib.osprey-new
    chmod 0644 $dir/$lib.osprey-new
    chown 0:0 $dir/$lib.osprey-new
    chcon u:object_r:vendor_file:s0 $dir/$lib.osprey-new
    [ "$(h $dir/$lib.osprey-new)" = "$(want $lib)" ]
done
for lib in $libs; do mv $dir/$lib.osprey-new $dir/$lib; done
installed=true
for lib in $libs; do echo "$(h $dir/$lib | cut -c1-16) $(ls -Z $dir/$lib)"; done
echo "installed $set_name; reboot to load"
