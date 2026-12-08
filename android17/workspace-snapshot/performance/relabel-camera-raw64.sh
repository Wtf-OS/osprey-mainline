#!/system/bin/sh
set -eu
[ "$(id -u)" = 0 ]
[ "$(getenforce)" = Enforcing ]
sha256sum /vendor/etc/selinux/precompiled_sepolicy | grep -q '^618fae8fca42919f3ed061d472e263e8d1a59c907eb5688fcede5a59bbfaaae0 '
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
restorecon -v /vendor/bin/libcamera/raw64_worker
ls -lZ /vendor/bin/libcamera/raw64_worker
