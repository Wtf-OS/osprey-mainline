#!/system/bin/sh
set -eu
cd /data/local/tmp/wifi-v22-live
[ "$(sha256sum libwifi-hal.so | cut -d " " -f 1)" = 19d920e52eeec68e1c5c4cabd4010bc1ef25b770249b1a9a4bc119a54abecd59 ]
[ "$(sha256sum /vendor/lib/libwifi-hal.so | cut -d " " -f 1)" = 13f6893bd7fa5a8f673c1433426f8ba6de2832e4c213dd555e4b900527726bae ]
svc wifi disable
setprop ctl.stop vendor.wifi_hal_legacy
sleep 2
[ "$(getprop init.svc.vendor.wifi_hal_legacy)" = stopped ]
cp libwifi-hal.so /vendor/lib/libwifi-hal.so.new
chmod 0644 /vendor/lib/libwifi-hal.so.new
chown 0:0 /vendor/lib/libwifi-hal.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/libwifi-hal.so.new
mv /vendor/lib/libwifi-hal.so.new /vendor/lib/libwifi-hal.so
[ "$(sha256sum /vendor/lib/libwifi-hal.so | cut -d " " -f 1)" = 19d920e52eeec68e1c5c4cabd4010bc1ef25b770249b1a9a4bc119a54abecd59 ]
sync
setprop ctl.start vendor.wifi_hal_legacy
svc wifi enable
echo WIFI_V22_INSTALLED
