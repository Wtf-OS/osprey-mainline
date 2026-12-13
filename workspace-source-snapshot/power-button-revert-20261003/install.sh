#!/system/bin/sh
set -eu
backup=/data/local/tmp/osprey-power-button-backup-20261003
mkdir -p "$backup"
echo '5f68e32295d018a377be7124848232f502aded520a90f09f001b724a1c1c7ea0  /system/framework/services.jar' | sha256sum -c -
echo '8a96899b6768ef12fea5eb209c6b8ed85819bc51272afefffe3c56d9c8eb16b3  /data/local/tmp/services-power-revert.jar' | sha256sum -c -
cp -p /system/framework/services.jar "$backup/services-before.jar"
mount -o remount,rw /
trap 'sync; if ! mount -o remount,ro /; then echo System_remains_rw_until_reboot >&2; fi' EXIT
cp /data/local/tmp/services-power-revert.jar /system/framework/services.jar.new
chown 0:0 /system/framework/services.jar.new
chmod 644 /system/framework/services.jar.new
chcon u:object_r:system_file:s0 /system/framework/services.jar.new
mv /system/framework/services.jar.new /system/framework/services.jar
sha256sum /system/framework/services.jar /system/lib/libhidlbase.so /vendor/lib/libhidlbase.so
sync