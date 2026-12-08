#!/system/bin/sh
# Swap the vendor SELinux policy on the system partition. Usage (root): sh install-sepolicy.sh new|orig
# Files come from /data/local/tmp/osprey-sepolicy/{new,orig}. Reboot afterwards.
set -eu
[ "$(getprop ro.product.device)" = osprey ]
mode=$1
stage=/data/local/tmp/osprey-sepolicy
disk=/dev/block/mmcblk0p41
dir=/vendor/etc/selinux
sha_orig_cil=520dbfcd28074aa7ecd68dc12acf47090fe845a5c1611e5c5e1af490c2295b5f
sha_orig_pre=394c42111c81330f958a78d71aad0ecf20d067f9402627fb87010e0090ac96ba
sha_new_cil=52abc399c15a57d78be2431fb8e61b9bbb92d0d50b4b5256307f27c45e8e62f5
sha_new_pre=c03c0e6e355ccaa4f39f1cc6c9afe66e9b037e61a012de9ba3a1e4f2013d51ac
case "$mode" in new) other=orig ;; orig) other=new ;; *) exit 2 ;; esac
h() { sha256sum "$1" | cut -d' ' -f1; }
w() { eval "echo \$sha_$1_$2"; }
for p in cil:vendor_sepolicy.cil pre:precompiled_sepolicy; do
    k=${p%%:*} f=${p#*:}
    c=$(h $dir/$f)
    [ "$c" = "$(w $mode $k)" ] || [ "$c" = "$(w $other $k)" ] || { echo "unexpected $f $c"; exit 1; }
    [ "$(h $stage/$mode/$f)" = "$(w $mode $k)" ]
done
grep -q '^/dev/root / ext4 ro,' /proc/mounts
done_ok=false
cleanup() {
    for f in vendor_sepolicy.cil precompiled_sepolicy; do
        if [ -f $dir/$f.osprey-old ]; then
            if $done_ok; then rm -f $dir/$f.osprey-old; else mv -f $dir/$f.osprey-old $dir/$f; fi
        fi
        rm -f $dir/$f.osprey-new
    done
    sync; mount -o remount,ro / || true; blockdev --setro $disk
}
trap cleanup EXIT
blockdev --setrw $disk
mount -o remount,rw /
for p in cil:vendor_sepolicy.cil pre:precompiled_sepolicy; do
    k=${p%%:*} f=${p#*:}
    ln $dir/$f $dir/$f.osprey-old
    cp $stage/$mode/$f $dir/$f.osprey-new
    chmod 0644 $dir/$f.osprey-new; chown 0:0 $dir/$f.osprey-new
    chcon u:object_r:vendor_configs_file:s0 $dir/$f.osprey-new
    [ "$(h $dir/$f.osprey-new)" = "$(w $mode $k)" ]
done
mv $dir/vendor_sepolicy.cil.osprey-new $dir/vendor_sepolicy.cil
mv $dir/precompiled_sepolicy.osprey-new $dir/precompiled_sepolicy
done_ok=true
ls -lZ $dir/vendor_sepolicy.cil $dir/precompiled_sepolicy
echo "installed $mode; reboot to load"
