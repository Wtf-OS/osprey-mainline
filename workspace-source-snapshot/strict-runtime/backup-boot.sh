#!/sbin/sh
set -e
export LD_LIBRARY_PATH=/sbin
/sbin/toybox grep -qx PARTNAME=boot /sys/class/block/mmcblk0p31/uevent
/sbin/toybox mkdir -p /data/strict-runtime
[ ! -e /data/strict-runtime/pre-strict-boot.img ]
/sbin/toybox dd if=/dev/mmcblk0p31 of=/data/strict-runtime/pre-strict-boot.img bs=1048576
/sbin/toybox sync
/sbin/toybox sha256sum /data/strict-runtime/pre-strict-boot.img
