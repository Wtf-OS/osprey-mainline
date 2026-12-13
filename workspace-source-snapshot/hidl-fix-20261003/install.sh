#!/system/bin/sh
set -eu
backup=/data/local/tmp/osprey-hidl-backup-20261003
mkdir -p "$backup"
echo '98329192139d057f7c8a39f80f6f6d165bafd6710239aaf0b02c1c1bdefc6cb2  /system/lib/libhidlbase.so' | sha256sum -c -
echo '17548f56230f1a039b2cc54f33d088a5b8e3c0f6bceaf40634785143f3819df1  /vendor/lib/libhidlbase.so' | sha256sum -c -
echo 'cb2b34757e9dc958a0c6fa011b9b9070697d45ab8119cfdd0fcf8007200f1b2b  /data/local/tmp/libhidlbase-system-fixed.so' | sha256sum -c -
echo '8be1ea357589d0f0781e60e2697d79e98b4628c16e469bf314d8f6a0e246b915  /data/local/tmp/libhidlbase-vendor-fixed.so' | sha256sum -c -
cp -p /system/lib/libhidlbase.so "$backup/libhidlbase-system-before.so"
cp -p /vendor/lib/libhidlbase.so "$backup/libhidlbase-vendor-before.so"
mount -o remount,rw /
trap 'sync; if ! mount -o remount,ro /; then echo System_remains_rw_until_reboot >&2; fi' EXIT
cp /data/local/tmp/libhidlbase-system-fixed.so /system/lib/libhidlbase.so.new
cp /data/local/tmp/libhidlbase-vendor-fixed.so /vendor/lib/libhidlbase.so.new
chown 0:0 /system/lib/libhidlbase.so.new /vendor/lib/libhidlbase.so.new
chmod 644 /system/lib/libhidlbase.so.new /vendor/lib/libhidlbase.so.new
chcon u:object_r:system_lib_file:s0 /system/lib/libhidlbase.so.new
chcon u:object_r:same_process_hal_file:s0 /vendor/lib/libhidlbase.so.new
mv /system/lib/libhidlbase.so.new /system/lib/libhidlbase.so
mv /vendor/lib/libhidlbase.so.new /vendor/lib/libhidlbase.so
sha256sum /system/lib/libhidlbase.so /vendor/lib/libhidlbase.so
sync