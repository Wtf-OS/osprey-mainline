from pathlib import Path
import shutil

p = Path(__file__).parent
root = Path('/home/debian/osprey-port/linux-mainline-osprey')
shutil.copy2(p / 'stml0xx-accel.c', root / 'drivers/misc/stml0xx-accel.c')
mk = root / 'drivers/misc/Makefile'
line = 'obj-$(CONFIG_STML0XX_ACCEL) += stml0xx-accel.o\n'
if line not in mk.read_text(): mk.write_text(mk.read_text() + line)
kconfig = root / 'drivers/misc/Kconfig'
block = '''config STML0XX_ACCEL
    tristate "Motorola STML0xx sensorhub accelerometer"
    depends on SPI && GPIOLIB && REGULATOR && OF
    help
      Read the Osprey accelerometer through the existing sensorhub firmware.
      Does not program sensorhub flash or expose other sensors.

'''
if 'config STML0XX_ACCEL\n' not in kconfig.read_text():
    kconfig.write_text(kconfig.read_text().replace('endmenu', block + 'endmenu'))
(root / 'arch/arm64/configs/osprey-sensors.config').write_text('CONFIG_STML0XX_ACCEL=m\n')
dts = root / 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey.dts'
block = '''
&blsp_spi3 {
    status = "okay";
    cs-gpios = <&tlmm 10 GPIO_ACTIVE_LOW>;
    sensorhub@0 {
        compatible = "motorola,stml0xx-accel";
        reg = <0>;
        spi-max-frequency = <4000000>;
        ready-gpios = <&tlmm 4 GPIO_ACTIVE_HIGH>;
        ack-gpios = <&tlmm 38 GPIO_ACTIVE_HIGH>;
        reset-gpios = <&tlmm 120 GPIO_ACTIVE_HIGH>;
        boot-gpios = <&tlmm 121 GPIO_ACTIVE_HIGH>;
        wake-gpios = <&tlmm 116 GPIO_ACTIVE_HIGH>;
        wakeirq-gpios = <&tlmm 52 GPIO_ACTIVE_HIGH>;
        sensor1-supply = <&pm8916_l6>;
        sensor2-supply = <&pm8916_l17>;
    };
};
'''
if 'motorola,stml0xx-accel' not in dts.read_text(): dts.write_text(dts.read_text() + block)
common = Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common')
shutil.copy2(p / 'stml0xx-accel.ko', common / 'mainline-boot/modules/stml0xx-accel.ko')
script = common / 'mainline-boot/osprey-hardware.sh'
block = '''
# Optional during bring-up: keep the system usable if sensorhub probing fails.
if ! grep -q '^stml0xx_accel ' /proc/modules; then
    insmod /vendor/lib/modules/stml0xx-accel.ko || echo "sensorhub module failed" >&2
fi
'''
if 'insmod /vendor/lib/modules/stml0xx-accel.ko' not in script.read_text():
    script.write_text(script.read_text() + block)
mk = common / 'mainline.mk'
line = '\nPRODUCT_COPY_FILES += frameworks/native/data/etc/android.hardware.sensor.accelerometer.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.sensor.accelerometer.xml\n'
if line not in mk.read_text(): mk.write_text(mk.read_text() + line)
