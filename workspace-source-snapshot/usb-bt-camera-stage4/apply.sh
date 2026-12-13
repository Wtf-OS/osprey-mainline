#!/sbin/sh
# stage4: fix SELinux labels (camera+BT) + add USB/WiFi HALs to on-device manifest
SYS=/system_root/system
mount /system_root 2>/dev/null || true

echo "== stage4: relabel binaries =="
chcon u:object_r:hal_bluetooth_default_exec:s0 $SYS/vendor/bin/hw/android.hardware.bluetooth@1.0-service-qti
echo "bt chcon rc=$?"
chcon u:object_r:hal_camera_default_exec:s0 $SYS/vendor/bin/mm-qcamera-daemon
echo "cam chcon rc=$?"
ls $SYS/vendor/bin/hw/android.hardware.bluetooth@1.0-service-qti $SYS/vendor/bin/mm-qcamera-daemon
echo "ls rc=$?"

echo "== stage4: patch manifest.xml =="
M=$SYS/vendor/etc/vintf/manifest.xml
mkdir -p /cache/stage4-backup
cp -p $M /cache/stage4-backup/manifest.xml
echo "backup rc=$?"
if grep -q 'android.hardware.usb.gadget' $M; then
  echo "manifest already has usb.gadget, skipping insert"
else
  grep -v '</manifest>' $M > /tmp/manifest.new
  echo "strip rc=$?"
  cat >> /tmp/manifest.new <<'EOF'
    <hal format="hidl">
        <name>android.hardware.wifi</name>
        <transport>hwbinder</transport>
        <fqname>@1.0::IWifi/default</fqname>
    </hal>
    <hal format="hidl">
        <name>android.hardware.wifi.supplicant</name>
        <transport>hwbinder</transport>
        <fqname>@1.0::ISupplicant/default</fqname>
    </hal>
    <hal format="hidl">
        <name>android.hardware.usb</name>
        <transport>hwbinder</transport>
        <fqname>@1.0::IUsb/default</fqname>
    </hal>
    <hal format="hidl">
        <name>android.hardware.usb.gadget</name>
        <transport>hwbinder</transport>
        <fqname>@1.0::IUsbGadget/default</fqname>
    </hal>
</manifest>
EOF
  echo "append rc=$?"
  cp /tmp/manifest.new $M
  echo "copy rc=$?"
  grep -c 'IUsbGadget' $M || echo "verify grep rc=$?"
fi
chown 0:0 $M
chmod 0644 $M
sync
echo "stage4 done"
exit 0
