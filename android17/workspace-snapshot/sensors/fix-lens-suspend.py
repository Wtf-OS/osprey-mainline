from pathlib import Path
f=Path('/home/debian/osprey-port/linux-mainline-osprey/drivers/media/i2c/ak7375.c')
s=f.read_text();old='SET_SYSTEM_SLEEP_PM_OPS(ak7375_vcm_suspend, ak7375_vcm_resume)';assert old in s
s=s.replace(old,'SET_SYSTEM_SLEEP_PM_OPS(pm_runtime_force_suspend, pm_runtime_force_resume)')
old='''	if (ret) {
		dev_err(dev, "%s I2C failure: %d\\n", __func__, ret);
		return ret;
	}

	for (val ='''
new='''	if (ret) {
		dev_err(dev, "%s I2C failure: %d\\n", __func__, ret);
		regulator_bulk_disable(ARRAY_SIZE(ak7375_supply_names), ak7375_dev->supplies);
		return ret;
	}

	for (val ='''
assert old in s;s=s.replace(old,new);f.write_text(s)
