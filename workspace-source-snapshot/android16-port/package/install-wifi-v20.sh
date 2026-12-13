#!/system/bin/sh
set -eu
src=/data/local/tmp/android.hardware.wifi.supplicant-service.rc
dst=/vendor/etc/init/android.hardware.wifi.supplicant-service.rc
[ "$(sha256sum "$src" | cut -d ' ' -f 1)" = 72a3f1662472db5e34211de59ad71eb550e801bdd9e96c8c13badea734c01769 ]
[ ! -e "$dst" ] && [ ! -L "$dst" ]
cp "$src" "$dst.new"
chmod 0644 "$dst.new"
chown 0:0 "$dst.new"
chcon u:object_r:vendor_configs_file:s0 "$dst.new"
mv "$dst.new" "$dst"
sync
echo WIFI_V20_INSTALLED
