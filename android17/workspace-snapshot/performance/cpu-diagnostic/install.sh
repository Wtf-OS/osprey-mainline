#!/system/bin/sh
set -eu
cd /data/local/tmp/osprey-cpu-diagnostic
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(cat /sys/class/block/mmcblk0p31/size)" = 32768 ]
[ "$(sha256sum /dev/block/mmcblk0p31 | cut -d ' ' -f1)" = 39ebdd53ea65982f4cfc25d6a75ca73c790cf39bf17f92db50872ffcfb2a7525 ]
sha256sum -c payload.sha256
dd if=/dev/block/mmcblk0p31 of=boot-before.img bs=4096
tar -cf modules-before.tar -C /vendor/lib modules
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
for module in modules/*.ko; do
    name=${module##*/}
    cp "$module" "/vendor/lib/modules/$name.new"
    chmod 0644 "/vendor/lib/modules/$name.new"
    chown 0:0 "/vendor/lib/modules/$name.new"
    chcon u:object_r:vendor_file:s0 "/vendor/lib/modules/$name.new"
    mv "/vendor/lib/modules/$name.new" "/vendor/lib/modules/$name"
done
sync
dd if=boot.img of=/dev/block/mmcblk0p31 bs=4096
sync
[ "$(sha256sum /dev/block/mmcblk0p31 | cut -d ' ' -f1)" = 9cc55aa51892696a061e42f74ccce66b7eaea2fcc1d34797c4ddcf30409926e9 ]
