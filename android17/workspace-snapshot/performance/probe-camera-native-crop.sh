#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
[ "$(uname -r)" = 7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty ]
am force-stop com.android.camera2
stop vendor.camera-provider-2-4
sleep 3
for name in qcom_camss s5k3m2 s5k5e2; do
    [ "$(cat /sys/module/$name/refcnt)" = 0 ] || { start vendor.camera-provider-2-4; exit 1; }
done
restore() {
    for name in qcom_camss s5k3m2 s5k5e2; do
        [ ! -d /sys/module/$name ] || rmmod "$name" || true
    done
    insmod /vendor/lib/modules/s5k3m2.ko
    insmod /vendor/lib/modules/s5k5e2.ko
    insmod /vendor/lib/modules/qcom-camss.ko
    start vendor.camera-provider-2-4
}
trap restore EXIT
rmmod qcom_camss
rmmod s5k3m2
rmmod s5k5e2
insmod /data/local/tmp/camera-native-crop-modules/s5k3m2.ko
insmod /data/local/tmp/camera-native-crop-modules/s5k5e2.ko
insmod /vendor/lib/modules/qcom-camss.ko
for count in 1 2 3 4 5 6 7 8 9 10; do
    [ ! -e /dev/media0 ] || break
    sleep 1
done
[ -e /dev/media0 ]
restorecon /dev/media* /dev/video* /dev/v4l-subdev*
trap - EXIT
echo 'Both native-crop sensor modules loaded; originals remain on disk.'
