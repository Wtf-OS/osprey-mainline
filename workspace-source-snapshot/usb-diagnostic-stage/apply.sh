#!/sbin/sh
set -e
echo '4dabbb27cef344e678b94a89709af93922e6c02bb4fe68ac9eb4453a276cfc78  /tmp/lineage-usb-snapshot.rc' | sha256sum -c -
echo '3efb04084628920fbed21f3917d162a9799b91b8d9f301e755daf09f53add36e  /tmp/lineage-usb-snapshot.sh' | sha256sum -c -
grep -q ' /system_root ' /proc/mounts || mount -t ext4 /dev/block/bootdevice/by-name/system /system_root
cp /tmp/lineage-usb-snapshot.rc /system_root/system/vendor/etc/init/lineage-usb-snapshot.rc
cp /tmp/lineage-usb-snapshot.sh /system_root/system/vendor/bin/lineage-usb-snapshot.sh
chown 0:0 /system_root/system/vendor/etc/init/lineage-usb-snapshot.rc /system_root/system/vendor/bin/lineage-usb-snapshot.sh
chmod 0644 /system_root/system/vendor/etc/init/lineage-usb-snapshot.rc
chmod 0755 /system_root/system/vendor/bin/lineage-usb-snapshot.sh
chcon u:object_r:vendor_file:s0 /system_root/system/vendor/etc/init/lineage-usb-snapshot.rc /system_root/system/vendor/bin/lineage-usb-snapshot.sh
sync
