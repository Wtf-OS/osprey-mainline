#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
[ "$(uname -r)" = 7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty ]
module=/vendor/lib/modules/msm.ko
replacement=/data/local/tmp/msm-cached-prime-import.ko
[ "$(sha256sum "$module" | cut -d ' ' -f1)" = 87038c7bdb749f4fdb78ba564a174d2efdba1402751cfa6d07b9d7bb201bfb8b ]
[ "$(sha256sum "$replacement" | cut -d ' ' -f1)" = 606153599d86ecd97ac5e82ea6199619a626310482b022790afbf46fe1ec9d98 ]
cp "$module" /data/local/tmp/msm-before-cached-prime-import.ko
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
cp "$replacement" "$module.new"
chmod 0644 "$module.new"
chown 0:0 "$module.new"
chcon u:object_r:vendor_file:s0 "$module.new"
[ "$(sha256sum "$module.new" | cut -d ' ' -f1)" = 606153599d86ecd97ac5e82ea6199619a626310482b022790afbf46fe1ec9d98 ]
mv "$module.new" "$module"
restorecon "$module"
[ "$(sha256sum "$module" | cut -d ' ' -f1)" = 606153599d86ecd97ac5e82ea6199619a626310482b022790afbf46fe1ec9d98 ]
echo 'MSM split PRIME import installed; ordinary reboot required.'
