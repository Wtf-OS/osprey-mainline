#!/sbin/sh
set -e
export LD_LIBRARY_PATH=/sbin
/sbin/toybox grep -qx PARTNAME=boot /sys/class/block/mmcblk0p31/uevent
old=$(/sbin/toybox sha256sum /dev/mmcblk0p31)
[ "${old%% *}" = 2562aa14c276e30dcedc052e36019895dafc04db0a3d989b9f5775e52e990e81 ]
new=$(/sbin/toybox sha256sum /data/strict-runtime/boot-strict.img)
[ "${new%% *}" = 415478b0ed72290106452c838fb615c0b253845683f840c46de75ea647f1c9f4 ]
backup=$(/sbin/toybox sha256sum /data/strict-runtime/pre-strict-boot.img)
[ "${backup%% *}" = "${old%% *}" ]
/sbin/toybox touch /data/strict-runtime/enabled
/sbin/toybox dd if=/data/strict-runtime/boot-strict.img of=/dev/mmcblk0p31 bs=1048576
/sbin/toybox sync
written=$(/sbin/toybox sha256sum /dev/mmcblk0p31)
[ "${written%% *}" = "${new%% *}" ]
echo STRICT_BOOT_INSTALLED
