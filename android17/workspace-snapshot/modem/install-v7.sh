#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(cat /sys/class/block/mmcblk0p31/size)" = 32768 ]
[ "$(sha256sum /dev/block/mmcblk0p31 | cut -d ' ' -f1)" = 256b89e6569c1037c921e85c5f46ce84d0dd04944b02dfe0374633d6b31e9ae2 ]
[ "$(sha256sum /data/local/tmp/boot-a17-modem-v7.img | cut -d ' ' -f1)" = 55ce1b445491efbd7dee2ad111ecfab609b072038969833c925f43e140823219 ]
dd if=/data/local/tmp/boot-a17-modem-v7.img of=/dev/block/mmcblk0p31 bs=4096
sync
[ "$(sha256sum /dev/block/mmcblk0p31 | cut -d ' ' -f1)" = 55ce1b445491efbd7dee2ad111ecfab609b072038969833c925f43e140823219 ]
echo 'MPSS-enabled boot written and verified; no modem firmware or EFS partition modified'
