#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
[ "$(sha256sum /init.osprey.rc | cut -d ' ' -f1)" = 350de78fe116c1e510689c17e2380108c8045cf83de444a481b2290d18cb2d58 ]
cp /init.osprey.rc /data/local/tmp/venus-kernel-stage/init-before.rc
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
cp /data/local/tmp/init-venus.osprey.rc /init.osprey.rc.new
chown root:root /init.osprey.rc.new
chmod 0644 /init.osprey.rc.new
chcon u:object_r:rootfs:s0 /init.osprey.rc.new
mv /init.osprey.rc.new /init.osprey.rc
# Restore the unused helper changed by the first probe; init loads the modules.
cp /data/local/tmp/venus-kernel-stage/hardware-before.sh /vendor/bin/osprey-hardware.sh
chown root:root /vendor/bin/osprey-hardware.sh
chmod 0755 /vendor/bin/osprey-hardware.sh
chcon u:object_r:vendor_file:s0 /vendor/bin/osprey-hardware.sh
echo 'Venus modules are now in the actual init action for the next boot.'
