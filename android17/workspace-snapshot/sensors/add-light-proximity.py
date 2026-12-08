from pathlib import Path
p=Path(__file__).parent
f=p/'stml0xx-accel.c'
s=f.read_text()
needle='static DEVICE_ATTR_RO(accel_xyz);'
assert needle in s
s=s.replace(needle,'''static DEVICE_ATTR_RO(accel_xyz);
static ssize_t light_lux_show(struct device *dev, struct device_attribute *attr, char *buf)
{
    u8 data[2];
    int ret = reg_transfer(dev_get_drvdata(dev), 0x6a, data, 2, true);
    return ret ? ret : sysfs_emit(buf, "%u\\n", get_unaligned_be16(data));
}
static DEVICE_ATTR_RO(light_lux);
static ssize_t proximity_show(struct device *dev, struct device_attribute *attr, char *buf)
{
    u8 data;
    int ret = reg_transfer(dev_get_drvdata(dev), 0x6c, &data, 1, true);
    if (ret) return ret;
    if (data > 2) return -ERANGE;
    return sysfs_emit(buf, "%u\\n", data);
}
static DEVICE_ATTR_RO(proximity);''')
s=s.replace('&dev_attr_accel_xyz.attr, NULL', '&dev_attr_accel_xyz.attr, &dev_attr_light_lux.attr, &dev_attr_proximity.attr, NULL')
s=s.replace('enabled[] = {1, 0, 0};', '''enabled[] = {0x21, 0, 0};
    u8 wake_enabled[] = {2, 0, 0}, als_period[] = {0, 200};
    // CT406 calibration from msm8916-osprey.dtsi and inherited moto-common defaults.
    u8 calibration[] = {0,150, 0,115, 0,100, 3,2,
        3,134, 6,147, 0,128, 1,31, 1,222, 0,128};''')
s=s.replace('    if (!ret) ret = reg_transfer(h, 0x1a, enabled, 3, false);', '''    if (!ret) ret = reg_transfer(h, 0x13, &period, 1, false);
    if (!ret) ret = reg_transfer(h, 0x33, calibration, sizeof(calibration), false);
    if (!ret) ret = reg_transfer(h, 0x6f, als_period, 2, false);
    if (!ret) ret = reg_transfer(h, 0x1a, enabled, 3, false);
    if (!ret) ret = reg_transfer(h, 0x1b, wake_enabled, 3, false);''')
s=s.replace('accelerometer configuration', 'sensorhub configuration')
f.write_text(s)
assert len(bytes([0,150,0,115,0,100,3,2,3,134,6,147,0,128,1,31,1,222,0,128])) == 20
