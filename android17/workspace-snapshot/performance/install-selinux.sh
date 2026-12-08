#!/system/bin/sh
set -eu
cd /data/local/tmp/osprey-selinux-stage
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Permissive ]
for mapping in modemst1:19 modemst2:20 fsg:23 fsc:24; do
    grep -qx "PARTNAME=${mapping%:*}" "/sys/class/block/mmcblk0p${mapping#*:}/uevent"
done
[ "$(sha256sum /vendor/etc/selinux/vendor_file_contexts | cut -d ' ' -f1)" = b22c60266698479c8a6436141d7f888ecf48eaf85fecfdcb454bbf0ae5bf75c6 ]
[ "$(sha256sum /system/etc/selinux/plat_sepolicy.cil | cut -d ' ' -f1)" = 11e3285949b06b8bc239b6429c299ceac52d644947f6fb5feb6dff349202edeb ]
[ "$(sha256sum /system/etc/selinux/plat_service_contexts | cut -d ' ' -f1)" = b064f5afc2f49bd48452a5a1ec143bed23201fe3f9c6182f9c060dcd5e65662e ]
[ "$(sha256sum /system/bin/iptables | cut -d ' ' -f1)" = 92260ced5b9327596ebf55edcdda2eb2436bd4c6b6f7855e9b1be2d7ed76f5aa ]
[ "$(sha256sum /init.osprey.rc | cut -d ' ' -f1)" = bdbf410dcf6acc558735dea571420b962dc223fb031b773e82b71f734822f600 ]
[ "$(sha256sum /vendor/etc/init/osprey-modem.rc | cut -d ' ' -f1)" = 41dbee73c1a961f2652915c07ead134f33288b9c6006e6599e2c3a4fbc34c8ab ]
[ "$(sha256sum /vendor/etc/fstab.osprey | cut -d ' ' -f1)" = a48c023b6a86c28a1ae275a966551c666d254b070cf98b690112f2125b03f2c9 ]
sha256sum -c payload.sha256
tar -cf /data/local/tmp/osprey-selinux-before-native-init.tar -C / init.osprey.rc system/etc/selinux system/bin/iptables vendor/etc/selinux vendor/etc/init/sensors-osprey.rc vendor/etc/init/osprey-radio.rc vendor/etc/init/osprey-modem.rc vendor/etc/fstab.osprey vendor/bin/osprey-modem.sh
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
for source in init.osprey.rc system/etc/selinux/plat_sepolicy.cil system/etc/selinux/plat_service_contexts system/bin/iptables vendor/etc/selinux/* vendor/etc/init/*.rc vendor/etc/fstab.osprey vendor/bin/osprey-modem.sh; do
    [ -f "$source" ]
    destination=/$source
    cp "$source" "$destination.new"
    case "$source" in
        init.osprey.rc) chmod 0644 "$destination.new"; label=rootfs ;;
        system/etc/selinux/plat_sepolicy.cil) chmod 0644 "$destination.new"; label=sepolicy_file ;;
        system/etc/selinux/plat_service_contexts) chmod 0644 "$destination.new"; label=service_contexts_file ;;
        system/bin/iptables) chmod 0755 "$destination.new"; label=system_file ;;
        vendor/bin/*) chmod 0755 "$destination.new"; label=vendor_file ;;
        *) chmod 0644 "$destination.new"; label=vendor_configs_file ;;
    esac
    chown 0:0 "$destination.new"
    chcon u:object_r:$label:s0 "$destination.new"
    mv "$destination.new" "$destination"
done
chcon u:object_r:hal_sensors_default_exec:s0 /vendor/bin/hw/android.hardware.sensors-service.osprey
chcon u:object_r:hal_radio_default_exec:s0 /vendor/bin/hw/android.hardware.radio-service.osprey
chcon u:object_r:hal_graphics_composer_default_exec:s0 /vendor/bin/hw/android.hardware.composer.hwc3-service.drm
chcon u:object_r:hal_graphics_allocator_default_exec:s0 /vendor/bin/hw/android.hardware.graphics.allocator-service.minigbm
chcon u:object_r:file_contexts_file:s0 /system/vendor/odm/etc/selinux/odm_file_contexts
restorecon -RF /system/vendor/odm/etc/selinux /vendor/etc/selinux /vendor/etc/init/sensors-osprey.rc /vendor/etc/init/osprey-radio.rc
restorecon -RF /system/vendor/etc /system/vendor/lib
[ ! -d /system/vendor/lib64 ] || restorecon -RF /system/vendor/lib64
sync
echo 'Policy and HAL transitions installed; permissive remains enabled'
