#!/system/bin/sh
set -eu
for name in mc videodev v4l2-cci v4l2-async v4l2-fwnode videobuf2-common videobuf2-memops videobuf2-dma-sg videobuf2-v4l2 qcom-camss ak7375 s5k3m2 s5k5e2 i2c-dev led-class-flash leds-sky81296; do
    grep -q "^${name//-/_} " /proc/modules || insmod "/vendor/lib/modules/$name.ko"
done
ls -l /dev/media* /dev/video* /dev/v4l-subdev*
dmesg | tail -n 50
