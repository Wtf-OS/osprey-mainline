#!/sbin/sh
set -e
export LD_LIBRARY_PATH=/sbin
/sbin/toybox grep -qx PARTNAME=boot /sys/class/block/mmcblk0p31/uevent
old=$(/sbin/toybox sha256sum /dev/mmcblk0p31)
[ "${old%% *}" = 415478b0ed72290106452c838fb615c0b253845683f840c46de75ea647f1c9f4 ]
new=$(/sbin/toybox sha256sum /data/strict-runtime/boot-quota-ipsec.img)
[ "${new%% *}" = 3297fba7ae4028de475724fedae37bd584b51edf1755da5ea712264662b5c129 ]
if [ ! -e /data/strict-runtime/pre-quota-boot.img ]; then
    /sbin/toybox dd if=/dev/mmcblk0p31 of=/data/strict-runtime/pre-quota-boot.img bs=1048576
fi
backup=$(/sbin/toybox sha256sum /data/strict-runtime/pre-quota-boot.img)
[ "${backup%% *}" = "${old%% *}" ]
/sbin/toybox dd if=/data/strict-runtime/boot-quota-ipsec.img of=/dev/mmcblk0p31 bs=1048576
/sbin/toybox sync
written=$(/sbin/toybox sha256sum /dev/mmcblk0p31)
[ "${written%% *}" = "${new%% *}" ]
echo QUOTA_IPSEC_BOOT_INSTALLED
