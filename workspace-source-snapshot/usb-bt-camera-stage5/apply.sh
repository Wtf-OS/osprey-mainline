#!/sbin/sh
# stage5: install WiFi + USB HAL binaries from crDroid donor (same msm8916 device)
SYS=/system_root/system
mount /system_root 2>/dev/null || true
mkdir -p /cache/stage5-backup

echo "== stage5: services =="
cp -p $SYS/vendor/bin/hw/android.hardware.wifi@1.0-service /cache/stage5-backup/ 2>/dev/null || true
cp -p $SYS/vendor/bin/hw/android.hardware.usb@1.0-service.basic /cache/stage5-backup/ 2>/dev/null || true
cp /tmp/wifi-service $SYS/vendor/bin/hw/android.hardware.wifi@1.0-service
echo "wifi bin rc=$?"
cp /tmp/usb-service-basic $SYS/vendor/bin/hw/android.hardware.usb@1.0-service.basic
echo "usb bin rc=$?"
chcon u:object_r:hal_wifi_default_exec:s0 $SYS/vendor/bin/hw/android.hardware.wifi@1.0-service
chcon u:object_r:hal_usb_default_exec:s0 $SYS/vendor/bin/hw/android.hardware.usb@1.0-service.basic
chmod 0755 $SYS/vendor/bin/hw/android.hardware.wifi@1.0-service $SYS/vendor/bin/hw/android.hardware.usb@1.0-service.basic

echo "== stage5: init rc =="
cp /tmp/wifi.rc $SYS/vendor/etc/init/android.hardware.wifi@1.0-service.rc
echo "wifi rc rc=$?"
cp /tmp/usb.rc $SYS/vendor/etc/init/android.hardware.usb@1.0-service.basic.rc
echo "usb rc rc=$?"
chcon u:object_r:vendor_configs_file:s0 $SYS/vendor/etc/init/android.hardware.wifi@1.0-service.rc $SYS/vendor/etc/init/android.hardware.usb@1.0-service.basic.rc
chmod 0644 $SYS/vendor/etc/init/android.hardware.wifi@1.0-service.rc $SYS/vendor/etc/init/android.hardware.usb@1.0-service.basic.rc

echo "== stage5: vendor libs =="
cp /tmp/libwifi-hal.so $SYS/vendor/lib/libwifi-hal.so
echo "wifi-hal rc=$?"
cp /tmp/libcld80211.so $SYS/vendor/lib/libcld80211.so
echo "cld rc=$?"
chcon u:object_r:vendor_file:s0 $SYS/vendor/lib/libwifi-hal.so $SYS/vendor/lib/libcld80211.so
chmod 0644 $SYS/vendor/lib/libwifi-hal.so $SYS/vendor/lib/libcld80211.so

echo "== stage5: system HIDL libs =="
cp /tmp/ahw10.so $SYS/lib/android.hardware.wifi@1.0.so
cp /tmp/ahw11.so $SYS/lib/android.hardware.wifi@1.1.so
cp /tmp/ahw12.so $SYS/lib/android.hardware.wifi@1.2.so
cp /tmp/ahw13.so $SYS/lib/android.hardware.wifi@1.3.so
cp /tmp/ahw14.so $SYS/lib/android.hardware.wifi@1.4.so
cp /tmp/ahw15.so $SYS/lib/android.hardware.wifi@1.5.so
cp /tmp/ahu10.so $SYS/lib/android.hardware.usb@1.0.so
echo "hidl libs rc=$?"
chcon u:object_r:system_lib_file:s0 $SYS/lib/android.hardware.wifi@1.0.so $SYS/lib/android.hardware.wifi@1.1.so $SYS/lib/android.hardware.wifi@1.2.so $SYS/lib/android.hardware.wifi@1.3.so $SYS/lib/android.hardware.wifi@1.4.so $SYS/lib/android.hardware.wifi@1.5.so $SYS/lib/android.hardware.usb@1.0.so
chmod 0644 $SYS/lib/android.hardware.wifi@1.0.so $SYS/lib/android.hardware.wifi@1.1.so $SYS/lib/android.hardware.wifi@1.2.so $SYS/lib/android.hardware.wifi@1.3.so $SYS/lib/android.hardware.wifi@1.4.so $SYS/lib/android.hardware.wifi@1.5.so $SYS/lib/android.hardware.usb@1.0.so
chown 0:0 $SYS/vendor/bin/hw/android.hardware.wifi@1.0-service $SYS/vendor/bin/hw/android.hardware.usb@1.0-service.basic
sync
echo "stage5 done"
exit 0
