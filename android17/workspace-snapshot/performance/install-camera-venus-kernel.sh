#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
[ "$(uname -r)" = 7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty ]
cd /data/local/tmp/venus-kernel-stage
boot=/dev/block/mmcblk0p31
[ "$(cat /sys/class/block/mmcblk0p31/size)" = 32768 ]
[ "$(sha256sum "$boot" | cut -d ' ' -f1)" = ba71906e0f4fc8bb427082b1bb50f995360668d0fdb91e821527b9741f528f79 ]
[ "$(sha256sum boot.img | cut -d ' ' -f1)" = bc3420d84aacb2152003e4145fdf41cf9659e37325d6688f312debb30c19fffb ]
dd if="$boot" of=boot-before.img bs=4096
cp /vendor/bin/osprey-hardware.sh hardware-before.sh
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
mkdir -p /vendor/firmware/qcom/venus-1.8
for name in videobuf2-dma-contig v4l2-mem2mem venus-core venus-enc; do
    cp "$name.ko" "/vendor/lib/modules/$name.ko.new"
    chmod 0644 "/vendor/lib/modules/$name.ko.new"
    chown root:root "/vendor/lib/modules/$name.ko.new"
    chcon u:object_r:vendor_file:s0 "/vendor/lib/modules/$name.ko.new"
    mv "/vendor/lib/modules/$name.ko.new" "/vendor/lib/modules/$name.ko"
done
cp venus.mbn /vendor/firmware/qcom/venus-1.8/venus.mbn
chmod 0644 /vendor/firmware/qcom/venus-1.8/venus.mbn
restorecon -RF /vendor/firmware/qcom/venus-1.8
cp osprey-hardware.sh /vendor/bin/osprey-hardware.sh.new
chmod 0755 /vendor/bin/osprey-hardware.sh.new
chown root:root /vendor/bin/osprey-hardware.sh.new
chcon u:object_r:vendor_file:s0 /vendor/bin/osprey-hardware.sh.new
mv /vendor/bin/osprey-hardware.sh.new /vendor/bin/osprey-hardware.sh
restorecon /vendor/bin/osprey-hardware.sh
sync
dd if=boot.img of="$boot" bs=4096
sync
if [ "$(sha256sum "$boot" | cut -d ' ' -f1)" != bc3420d84aacb2152003e4145fdf41cf9659e37325d6688f312debb30c19fffb ]; then
    dd if=boot-before.img of="$boot" bs=4096
    sync
    exit 1
fi
echo 'Venus kernel probe installed, data preserved; reboot required.'
