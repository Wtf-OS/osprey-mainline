#!/sbin/sh
set -e
echo '4dabbb27cef344e678b94a89709af93922e6c02bb4fe68ac9eb4453a276cfc78  /tmp/lineage-usb-snapshot.rc' | sha256sum -c -
echo '29cfce8918fdc66d57d0f275a2d1e0d153a34d9ddf5c26c22a097eea82875a5b  /tmp/lineage-usb-snapshot.sh' | sha256sum -c -
echo '2a34b810e5ba251ebbc8882aa1dcf74a138c7edd368db0d0d01db611463cb457  /tmp/init.qcom.rc' | sha256sum -c -
echo '4af0451ef946a138808f4be100dfc5a138d1b0b6a47ac1f29625ae7488d123a6  /tmp/android.hardware.bluetooth@1.0-service-qti.rc' | sha256sum -c -
echo '326ad21f7530d1b3efbac6d0d43ca16556657938ad7372f3526450539870d762  /tmp/cameraserver.rc' | sha256sum -c -
echo '104f24d082ebc5c0106c6668c6abc8041a79c4700492e07e65c297b160fa5af0  /tmp/libhidlbase_shim.so' | sha256sum -c -
echo '4f8dab2841d83a466f59c25b03c6cef68ef308fbef29a7567a32aa664c15e5c0  /tmp/libshims_camera.so' | sha256sum -c -
grep -q ' /system_root ' /proc/mounts || mount -t ext4 /dev/block/bootdevice/by-name/system /system_root
mkdir -p /cache/usb-bt-camera-backup
cp -p /system_root/system/vendor/etc/init/hw/init.qcom.rc /cache/usb-bt-camera-backup/init.qcom.rc
cp -p /system_root/system/vendor/etc/init/android.hardware.bluetooth@1.0-service-qti.rc /cache/usb-bt-camera-backup/android.hardware.bluetooth@1.0-service-qti.rc
cp -p /system_root/system/etc/init/cameraserver.rc /cache/usb-bt-camera-backup/cameraserver.rc
cp /tmp/init.qcom.rc /system_root/system/vendor/etc/init/hw/init.qcom.rc
cp /tmp/android.hardware.bluetooth@1.0-service-qti.rc /system_root/system/vendor/etc/init/android.hardware.bluetooth@1.0-service-qti.rc
cp /tmp/cameraserver.rc /system_root/system/etc/init/cameraserver.rc
cp /tmp/libhidlbase_shim.so /system_root/system/vendor/lib/libhidlbase_shim.so
cp /tmp/libshims_camera.so /system_root/system/lib/libshims_camera.so
cp /tmp/lineage-usb-snapshot.rc /system_root/system/vendor/etc/init/lineage-usb-snapshot.rc
cp /tmp/lineage-usb-snapshot.sh /system_root/system/vendor/bin/lineage-usb-snapshot.sh
chown 0:0 /system_root/system/vendor/etc/init/hw/init.qcom.rc /system_root/system/vendor/etc/init/android.hardware.bluetooth@1.0-service-qti.rc /system_root/system/etc/init/cameraserver.rc /system_root/system/vendor/lib/libhidlbase_shim.so /system_root/system/lib/libshims_camera.so /system_root/system/vendor/etc/init/lineage-usb-snapshot.rc /system_root/system/vendor/bin/lineage-usb-snapshot.sh
chmod 0644 /system_root/system/vendor/etc/init/hw/init.qcom.rc /system_root/system/vendor/etc/init/android.hardware.bluetooth@1.0-service-qti.rc /system_root/system/etc/init/cameraserver.rc /system_root/system/vendor/lib/libhidlbase_shim.so /system_root/system/lib/libshims_camera.so /system_root/system/vendor/etc/init/lineage-usb-snapshot.rc
chmod 0755 /system_root/system/vendor/bin/lineage-usb-snapshot.sh
chcon u:object_r:vendor_file:s0 /system_root/system/vendor/lib/libhidlbase_shim.so /system_root/system/vendor/etc/init/lineage-usb-snapshot.rc /system_root/system/vendor/bin/lineage-usb-snapshot.sh
chcon u:object_r:system_file:s0 /system_root/system/lib/libshims_camera.so
sync
