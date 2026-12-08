from pathlib import Path
p=Path(__file__).parent
f=p/'stml0xx-accel.c';s=f.read_text()
s=s.replace('#include <linux/module.h>','#include <linux/module.h>\n#include <linux/interrupt.h>\n#include <linux/pm_wakeirq.h>')
s=s.replace('*boot, *wake;', '*boot, *wake, *wakeirq;')
s=s.replace('static ssize_t proximity_show', '''static irqreturn_t wake_interrupt(int irq, void *data)
{
    struct hub *h = data;
    u8 packet[88];
    int ret = msg_transfer(h, 4, 0, packet, sizeof(packet), true);
    if (ret) return IRQ_HANDLED;
    if ((packet[0] & 2) && packet[6] <= 2) {
        WRITE_ONCE(h->proximity, packet[6]);
        pm_wakeup_event(&h->spi->dev, 1000);
    }
    return IRQ_HANDLED;
}
static void clear_wake(void *data)
{
    struct device *dev = data;
    dev_pm_clear_wake_irq(dev);
    device_init_wakeup(dev, false);
}

static ssize_t proximity_show''')
a=s.index('    u8 packet[88];',s.index('static ssize_t proximity_show'));b=s.index('\n}',a)
s=s[:a]+'''    int value = READ_ONCE(h->proximity);
    return value < 0 ? -EAGAIN : sysfs_emit(buf, "%u\\n", value);'''+s[b:]
s=s.replace('    int ret;\n    if (WARN_ON', '    int ret, irq;\n    if (WARN_ON')
s=s.replace('    return devm_device_add_group(dev, &attrs_group);', '''    h->wakeirq = devm_gpiod_get(dev, "wakeirq", GPIOD_IN);
    if (IS_ERR(h->wakeirq)) return PTR_ERR(h->wakeirq);
    irq = gpiod_to_irq(h->wakeirq);
    if (irq < 0) return irq;
    ret = devm_request_threaded_irq(dev, irq, NULL, wake_interrupt,
                                   IRQF_TRIGGER_RISING | IRQF_ONESHOT, "stml0xx-wake", h);
    if (ret) return ret;
    ret = device_init_wakeup(dev, true);
    if (ret) return ret;
    ret = devm_add_action_or_reset(dev, clear_wake, dev);
    if (ret) return ret;
    ret = dev_pm_set_wake_irq(dev, irq);
    if (ret) return ret;
    wake_interrupt(irq, h);
    return devm_device_add_group(dev, &attrs_group);''')
f.write_text(s)
f=p/'probe-overlay.dts';s=f.read_text().replace('wake-gpios = <0x49 116 0>;', 'wake-gpios = <0x49 116 0>;\n                wakeirq-gpios = <0x49 52 0>;');f.write_text(s)
f=p/'proximity.h';s=f.read_text().replace('// shortcut: awake polling; add wake-up capability after hub IRQ suspend support.', '// GPIO52 wakes the kernel; AOSP FMQ acknowledges wake-up events.')
s=s.replace('SensorInfo::SENSOR_FLAG_BITS_ON_CHANGE_MODE)', 'SensorInfo::SENSOR_FLAG_BITS_ON_CHANGE_MODE | SensorInfo::SENSOR_FLAG_BITS_WAKE_UP)');f.write_text(s)
r=Path('/home/debian/osprey-port')
(r/'lineage/device/motorola/msm8916-common/mainline-sensors/include/sensors-impl/proximity.h').write_text(s)
for f in (r/'linux-mainline-osprey/arch/arm64/boot/dts/qcom/msm8916-motorola-osprey.dts', p/'integrate-kernel.py'):
    s=f.read_text().replace('wake-gpios = <&tlmm 116 GPIO_ACTIVE_HIGH>;', 'wake-gpios = <&tlmm 116 GPIO_ACTIVE_HIGH>;\n        wakeirq-gpios = <&tlmm 52 GPIO_ACTIVE_HIGH>;');f.write_text(s)
