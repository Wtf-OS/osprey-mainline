#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
[ "$(uname -r)" = 7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty ]
module=/data/local/tmp/s5k3m2-video-modes.ko
original=/vendor/lib/modules/s5k3m2.ko
[ -s "$module" ] && [ -s "$original" ]
am force-stop com.android.camera2
setprop ctl.stop vendor.camera-provider-2-4
sleep 2
rmmod s5k3m2
if ! insmod "$module"; then
    insmod "$original"
    setprop ctl.start vendor.camera-provider-2-4
    exit 1
fi
setprop ctl.start vendor.camera-provider-2-4
echo 'Video sensor module loaded; original module is unchanged on disk.'
