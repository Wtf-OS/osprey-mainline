#!/system/bin/sh
set -eu
sha256sum -c /data/local/tmp/art-extension-fix/expected-bcp-sha256.txt
echo '9511193091c16b4c33c3639445f1be022514dae9a48fa09dfe35f6d5e08a4e1c  /system/framework/arm/boot.art' | sha256sum -c -
backup=/data/local/tmp/osprey-art-extension-backup-20261003
mkdir -p "$backup"
echo '264561fba1dde44f2b0707e738d2823bc3bf230736b718fbad403c0bd44dcf60  /data/local/tmp/art-extension-fix/extension.art' | sha256sum -c -
cp -p /system/framework/arm/boot-framework-adservices.art "$backup/extension.art"
echo '1639ec330ce67ca394a76ca66235390a302f64ec623f1f738e666856527a1e24  /data/local/tmp/art-extension-fix/extension.oat' | sha256sum -c -
cp -p /system/framework/arm/boot-framework-adservices.oat "$backup/extension.oat"
echo 'f0dbd9763a8b80a9cbd50d9a586d93025db61d08aba4896beeeb5f9ea0bbccd5  /data/local/tmp/art-extension-fix/extension.vdex' | sha256sum -c -
cp -p /system/framework/boot-framework-adservices.vdex "$backup/extension.vdex"
mount -o remount,rw /
trap 'sync; if ! mount -o remount,ro /; then echo System_remains_rw_until_reboot >&2; fi' EXIT
cp /data/local/tmp/art-extension-fix/extension.art /system/framework/arm/boot-framework-adservices.art.new
chown 0:0 /system/framework/arm/boot-framework-adservices.art.new
chmod 644 /system/framework/arm/boot-framework-adservices.art.new
chcon u:object_r:system_file:s0 /system/framework/arm/boot-framework-adservices.art.new
mv /system/framework/arm/boot-framework-adservices.art.new /system/framework/arm/boot-framework-adservices.art
cp /data/local/tmp/art-extension-fix/extension.oat /system/framework/arm/boot-framework-adservices.oat.new
chown 0:0 /system/framework/arm/boot-framework-adservices.oat.new
chmod 644 /system/framework/arm/boot-framework-adservices.oat.new
chcon u:object_r:system_file:s0 /system/framework/arm/boot-framework-adservices.oat.new
mv /system/framework/arm/boot-framework-adservices.oat.new /system/framework/arm/boot-framework-adservices.oat
cp /data/local/tmp/art-extension-fix/extension.vdex /system/framework/boot-framework-adservices.vdex.new
chown 0:0 /system/framework/boot-framework-adservices.vdex.new
chmod 644 /system/framework/boot-framework-adservices.vdex.new
chcon u:object_r:system_file:s0 /system/framework/boot-framework-adservices.vdex.new
mv /system/framework/boot-framework-adservices.vdex.new /system/framework/boot-framework-adservices.vdex
sync
sha256sum /system/framework/arm/boot-framework-adservices.art /system/framework/arm/boot-framework-adservices.oat /system/framework/boot-framework-adservices.vdex
