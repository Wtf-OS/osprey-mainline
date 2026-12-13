#!/sbin/sh
# stage6: clean re-apply of all proven fixes (no debug wrappers, no console)
SYS=/system_root/system
mount /system_root 2>/dev/null || true
mkdir -p /cache/stage6-backup
cp -p $SYS/vendor/etc/vintf/manifest.xml /cache/stage6-backup/manifest.xml
echo "backup rc=$?"

echo "== services =="
cp /tmp/wifi-service $SYS/vendor/bin/hw/android.hardware.wifi@1.0-service
echo "wifi bin rc=$?"
cp /tmp/usb-service-basic $SYS/vendor/bin/hw/android.hardware.usb@1.0-service.basic
echo "usb bin rc=$?"
chcon u:object_r:hal_wifi_default_exec:s0 $SYS/vendor/bin/hw/android.hardware.wifi@1.0-service
chcon u:object_r:hal_usb_default_exec:s0 $SYS/vendor/bin/hw/android.hardware.usb@1.0-service.basic
chmod 0755 $SYS/vendor/bin/hw/android.hardware.wifi@1.0-service $SYS/vendor/bin/hw/android.hardware.usb@1.0-service.basic
chown 0:0 $SYS/vendor/bin/hw/android.hardware.wifi@1.0-service $SYS/vendor/bin/hw/android.hardware.usb@1.0-service.basic

echo "== relabel bt+camera =="
chcon u:object_r:hal_bluetooth_default_exec:s0 $SYS/vendor/bin/hw/android.hardware.bluetooth@1.0-service-qti
echo "bt rc=$?"
chcon u:object_r:hal_camera_default_exec:s0 $SYS/vendor/bin/mm-qcamera-daemon
echo "cam rc=$?"

echo "== init rc =="
cp /tmp/wifi.rc $SYS/vendor/etc/init/android.hardware.wifi@1.0-service.rc
echo "wifi rc rc=$?"
cp /tmp/usb.rc $SYS/vendor/etc/init/android.hardware.usb@1.0-service.basic.rc
echo "usb rc rc=$?"
chcon u:object_r:vendor_configs_file:s0 $SYS/vendor/etc/init/android.hardware.wifi@1.0-service.rc $SYS/vendor/etc/init/android.hardware.usb@1.0-service.basic.rc
chmod 0644 $SYS/vendor/etc/init/android.hardware.wifi@1.0-service.rc $SYS/vendor/etc/init/android.hardware.usb@1.0-service.basic.rc
chown 0:0 $SYS/vendor/etc/init/android.hardware.wifi@1.0-service.rc $SYS/vendor/etc/init/android.hardware.usb@1.0-service.basic.rc

echo "== vendor libs =="
cp /tmp/libwifi-hal.so $SYS/vendor/lib/libwifi-hal.so
echo "wifi-hal rc=$?"
cp /tmp/libcld80211.so $SYS/vendor/lib/libcld80211.so
echo "cld rc=$?"
chcon u:object_r:vendor_file:s0 $SYS/vendor/lib/libwifi-hal.so $SYS/vendor/lib/libcld80211.so
chmod 0644 $SYS/vendor/lib/libwifi-hal.so $SYS/vendor/lib/libcld80211.so
chown 0:0 $SYS/vendor/lib/libwifi-hal.so $SYS/vendor/lib/libcld80211.so

echo "== system HIDL libs =="
cp /tmp/ahw10.so $SYS/lib/android.hardware.wifi@1.0.so
cp /tmp/ahw11.so $SYS/lib/android.hardware.wifi@1.1.so
cp /tmp/ahw12.so $SYS/lib/android.hardware.wifi@1.2.so
cp /tmp/ahw13.so $SYS/lib/android.hardware.wifi@1.3.so
cp /tmp/ahw14.so $SYS/lib/android.hardware.wifi@1.4.so
cp /tmp/ahw15.so $SYS/lib/android.hardware.wifi@1.5.so
cp /tmp/ahu10.so $SYS/lib/android.hardware.usb@1.0.so
echo "hidl rc=$?"
chcon u:object_r:system_lib_file:s0 $SYS/lib/android.hardware.wifi@1.0.so $SYS/lib/android.hardware.wifi@1.1.so $SYS/lib/android.hardware.wifi@1.2.so $SYS/lib/android.hardware.wifi@1.3.so $SYS/lib/android.hardware.wifi@1.4.so $SYS/lib/android.hardware.wifi@1.5.so $SYS/lib/android.hardware.usb@1.0.so
chmod 0644 $SYS/lib/android.hardware.wifi@1.0.so $SYS/lib/android.hardware.wifi@1.1.so $SYS/lib/android.hardware.wifi@1.2.so $SYS/lib/android.hardware.wifi@1.3.so $SYS/lib/android.hardware.wifi@1.4.so $SYS/lib/android.hardware.wifi@1.5.so $SYS/lib/android.hardware.usb@1.0.so
chown 0:0 $SYS/lib/android.hardware.wifi@1.0.so $SYS/lib/android.hardware.wifi@1.1.so $SYS/lib/android.hardware.wifi@1.2.so $SYS/lib/android.hardware.wifi@1.3.so $SYS/lib/android.hardware.wifi@1.4.so $SYS/lib/android.hardware.wifi@1.5.so $SYS/lib/android.hardware.usb@1.0.so

echo "== manifest (fqname-only, single wifi 1.5 + usb 1.0) =="
M=$SYS/vendor/etc/vintf/manifest.xml
if grep -q 'IWifi' $M; then
  echo "manifest already has wifi, skipping"
else
  grep -v '</manifest>' $M > /tmp/manifest.new
  echo "strip rc=$?"
  cat >> /tmp/manifest.new <<'EOF'
    <hal format="hidl">
        <name>android.hardware.usb</name>
        <transport>hwbinder</transport>
        <fqname>@1.0::IUsb/default</fqname>
    </hal>
    <hal format="hidl">
        <name>android.hardware.wifi</name>
        <transport>hwbinder</transport>
        <fqname>@1.5::IWifi/default</fqname>
    </hal>
</manifest>
EOF
  echo "append rc=$?"
  cp /tmp/manifest.new $M
  echo "copy rc=$?"
  chown 0:0 $M
  chmod 0644 $M
fi
sync
echo "stage6 done"
exit 0
