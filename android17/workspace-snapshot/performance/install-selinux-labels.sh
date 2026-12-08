#!/system/bin/sh
set -eu
cd /data/local/tmp/osprey-selinux-stage
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
case "$(getenforce)" in Permissive|Enforcing) ;; *) exit 1;; esac
case "$(sha256sum /init.osprey.rc | cut -d ' ' -f1)" in
    370254f05acf356069200725c642fac0a67ff1175ee85185b24eb6a524483838|350de78fe116c1e510689c17e2380108c8045cf83de444a481b2290d18cb2d58) ;;
    *) exit 1;;
esac
for file in system/etc/selinux/plat_sepolicy.cil system/etc/selinux/plat_service_contexts; do
    [ "$(sha256sum /$file | cut -d ' ' -f1)" = "$(sha256sum "$file" | cut -d ' ' -f1)" ]
done
sha256sum -c payload.sha256
for mapping in modemst1:19 modemst2:20 fsg:23 fsc:24; do
    grep -qx "PARTNAME=${mapping%:*}" "/sys/class/block/mmcblk0p${mapping#*:}/uevent"
done
[ -e /data/local/tmp/osprey-selinux-before-ordered-startup.tar ] || tar -cf /data/local/tmp/osprey-selinux-before-ordered-startup.tar -C / init.osprey.rc vendor/etc/selinux vendor/etc/fstab.osprey vendor/etc/init/osprey-modem.rc
[ -e /data/local/tmp/osprey-egl-before-float-fix.so ] || cp /vendor/lib/egl/libEGL_adreno.so /data/local/tmp/osprey-egl-before-float-fix.so
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro / || echo "Remount read-only pending restart: mapped policy files are busy"' EXIT
for source in vendor/etc/selinux/* vendor/etc/fstab.osprey vendor/etc/init/osprey-modem.rc vendor/etc/audio_effects.xml vendor/etc/ueventd.rc vendor/lib/egl/libEGL_adreno.so init.osprey.rc; do
    [ -f "$source" ]
    destination=/$source
    cp "$source" "$destination.new"
    chmod 0644 "$destination.new"
    chown 0:0 "$destination.new"
    if [ "$source" = vendor/etc/audio_effects.xml ]; then
        chcon u:object_r:vendor_configs_file:s0 "$destination.new"
    else
        chcon "$(ls -Zd "$destination" | awk '{print $1}')" "$destination.new"
    fi
    mv "$destination.new" "$destination"
    [ "$(sha256sum "$destination" | cut -d ' ' -f1)" = "$(sha256sum "$source" | cut -d ' ' -f1)" ]
done
echo "Hardware policy and native startup installed; SELinux: $(getenforce)"
