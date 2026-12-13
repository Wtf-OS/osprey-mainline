#!/system/bin/sh
set -eu
cd /data/local/tmp/wifi-v19-live
[ "$(sha256sum libwifi-hal.so | cut -d " " -f 1)" = 13f6893bd7fa5a8f673c1433426f8ba6de2832e4c213dd555e4b900527726bae ]
[ "$(sha256sum /vendor/lib/libwifi-hal.so | cut -d " " -f 1)" = 1ecd4fff0094b044ed16ca5cf2aa8a57b61ad639ad6734e7c885f1f28d48c2ad ]
[ "$(sha256sum libcld80211.so | cut -d " " -f 1)" = 3b5d4c7304bf30f6e7d08ab28a6d2a8e4e4c92a54bc581f670c7d1a1a314f0e0 ]
[ ! -e /vendor/lib/libcld80211.so ] && [ ! -L /vendor/lib/libcld80211.so ]
svc wifi disable
setprop ctl.stop vendor.wifi_hal_legacy
sleep 2
[ "$(getprop init.svc.vendor.wifi_hal_legacy)" = stopped ]
cp libwifi-hal.so /vendor/lib/libwifi-hal.so.new
chmod 0644 /vendor/lib/libwifi-hal.so.new
chown 0:0 /vendor/lib/libwifi-hal.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/libwifi-hal.so.new
mv /vendor/lib/libwifi-hal.so.new /vendor/lib/libwifi-hal.so
[ "$(sha256sum /vendor/lib/libwifi-hal.so | cut -d " " -f 1)" = 13f6893bd7fa5a8f673c1433426f8ba6de2832e4c213dd555e4b900527726bae ]
cp libcld80211.so /vendor/lib/libcld80211.so.new
chmod 0644 /vendor/lib/libcld80211.so.new
chown 0:0 /vendor/lib/libcld80211.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/libcld80211.so.new
mv /vendor/lib/libcld80211.so.new /vendor/lib/libcld80211.so
[ "$(sha256sum /vendor/lib/libcld80211.so | cut -d " " -f 1)" = 3b5d4c7304bf30f6e7d08ab28a6d2a8e4e4c92a54bc581f670c7d1a1a314f0e0 ]
sync
setprop ctl.start vendor.wifi_hal_legacy
svc wifi enable
echo WIFI_V19_INSTALLED
