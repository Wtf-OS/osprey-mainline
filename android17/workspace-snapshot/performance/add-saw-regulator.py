from pathlib import Path
import shutil

kernel = Path.home() / 'osprey-port/linux-mainline-osprey'
local = Path(__file__).parent
source = kernel / 'drivers/soc/qcom/spm.c'
text = source.read_text()
assert 'spm_reg_8916_l2_voltage' not in text, 'Already applied'
shutil.copy2(source, local / 'spm-before-cpu-voltage.c')

def replace(old, new):
    global text
    assert text.count(old) == 1, old
    text = text.replace(old, new)

replace('\tSPM_REG_PMIC_DATA_1,\n', '\tSPM_REG_PMIC_DATA_1,\n\tSPM_REG_PMIC_DATA_3,\n')
replace('\tunsigned int init_uV;\n', '\tunsigned int init_uV;\n\tbool voltage_only;\n')
replace('\tint reg_cpu;\n', '\tint reg_cpu;\n\tint voltage_error;\n')
replace('static const u16 spm_reg_offset_v2_3', '''static void smp_set_vdd_v3_0(void *data);

static const u16 spm_reg_offset_v3_0_voltage[SPM_REG_NR] = {
	[SPM_REG_PMIC_STS] = 0x14,
	[SPM_REG_RST] = 0x18,
	[SPM_REG_VCTL] = 0x1c,
	[SPM_REG_AVS_CTL] = 0x20,
	[SPM_REG_PMIC_DATA_3] = 0x4c,
};

static struct linear_range spm_8916_regulator_range =
	REGULATOR_LINEAR_RANGE(375000, 0, 78, 12500);

static const struct spm_reg_data spm_reg_8916_l2_voltage = {
	.reg_offset = spm_reg_offset_v3_0_voltage,
	.set_vdd = smp_set_vdd_v3_0,
	.range = &spm_8916_regulator_range,
	.ramp_delay = 1200,
	.voltage_only = true,
};

static const u16 spm_reg_offset_v2_3''')
replace('''	drv->volt_sel = selector;

	/* Always do the SAW register writes on the corresponding CPU */
	return smp_call_function_single(drv->reg_cpu, drv->reg_data->set_vdd, drv, true);
''', '''	unsigned int previous = drv->volt_sel;
	int ret;

	drv->voltage_error = 0;
	drv->volt_sel = selector;
	/* Always do the SAW register writes on the corresponding CPU */
	ret = smp_call_function_single(drv->reg_cpu, drv->reg_data->set_vdd, drv, true);
	if (!ret)
		ret = drv->voltage_error;
	if (ret)
		drv->volt_sel = previous;
	return ret;
''')
replace('''	return drv->volt_sel;
}

static const struct regulator_ops''', '''	if (drv->reg_data->voltage_only)
		return spm_register_read(drv, SPM_REG_PMIC_STS) & 0xff;
	return drv->volt_sel;
}

static const struct regulator_ops''')
replace('static int spm_get_cpu(struct device *dev)', '''static void smp_set_vdd_v3_0(void *data)
{
	struct spm_driver_data *drv = data;
	u32 vctl, data3, status;
	u32 selector = drv->volt_sel;

	if (!(readl_relaxed(drv->reg_base + 0x04) & BIT(2))) {
		drv->voltage_error = -ENODEV;
		return;
	}
	/* Hardware AVS needs its own voltage plan; never fight it with fixed OPPs. */
	if (spm_register_read(drv, SPM_REG_AVS_CTL) & BIT(0)) {
		drv->voltage_error = -EOPNOTSUPP;
		return;
	}
	if ((spm_register_read(drv, SPM_REG_PMIC_STS) & 0xff) == selector)
		return;

	vctl = spm_register_read(drv, SPM_REG_VCTL);
	data3 = spm_register_read(drv, SPM_REG_PMIC_DATA_3);
	vctl = (vctl & ~0x700ff) | selector;
	data3 = (data3 & ~0x700ff) | selector;
	spm_register_write(drv, SPM_REG_RST, 1);
	spm_register_write(drv, SPM_REG_VCTL, vctl);
	spm_register_write(drv, SPM_REG_PMIC_DATA_3, data3);
	wmb();
	drv->voltage_error = read_poll_timeout_atomic(spm_register_read, status,
			(status & 0xff) == selector, 1, 200, false,
			drv, SPM_REG_PMIC_STS);
	if (drv->voltage_error)
		dev_err_ratelimited(drv->dev, "SAW voltage timeout: requested %u, status %#x\\n",
				selector, status);
}

static int spm_get_cpu(struct device *dev)''')
replace('''	ret = spm_get_cpu(dev);
''', '''	/* The MSM8916 L2 controller supplies the shared cluster, accessed on CPU0. */
	ret = drv->reg_data->voltage_only ? 0 : spm_get_cpu(dev);
''')
start = text.index('\t/*\n\t * Program initial voltage, otherwise registration')
end = text.index('\n\trdev = devm_regulator_register', start)
text = text[:start] + '''	if (drv->reg_data->voltage_only) {
		/* Preserve the bootloader's voltage and PSCI low-power programming. */
		drv->volt_sel = spm_register_read(drv, SPM_REG_PMIC_STS) & 0xff;
		if (drv->volt_sel > drv->reg_data->range->max_sel)
			return -EINVAL;
		dev_info(dev, "L2 SAW voltage selector %u, AVS %#x\\n", drv->volt_sel,
			 spm_register_read(drv, SPM_REG_AVS_CTL));
	} else {
		ret = linear_range_get_selector_high(drv->reg_data->range,
					     drv->reg_data->init_uV,
					     &drv->volt_sel, &found);
		if (ret)
			return ret;
		smp_call_function_single(drv->reg_cpu, drv->reg_data->set_vdd, drv, true);
	}
''' + text[end:]
replace('''static const struct of_device_id spm_match_table[] = {
''', '''static const struct of_device_id spm_match_table[] = {
	{ .compatible = "qcom,msm8916-saw2-v3.0-l2-regulator",
	  .data = &spm_reg_8916_l2_voltage },
''')
replace('''	/* Write the SPM sequences first.. */
''', '''	if (drv->reg_data->voltage_only)
		return spm_register_regulator(&pdev->dev, drv);

	/* Write the SPM sequences first.. */
''')
source.write_text(text)

dt = kernel / 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dts'
shutil.copy2(dt, local / 'osprey-before-cpu-voltage.dts')
dt.write_text(dt.read_text() + '''
&soc {
	power-manager@b012000 {
		compatible = "qcom,msm8916-saw2-v3.0-l2-regulator", "qcom,saw2";
		reg = <0x0b012000 0x1000>;
		cpu_voltage: regulator {
			regulator-name = "osprey-cpu";
			regulator-min-microvolt = <1150000>;
			regulator-max-microvolt = <1162500>;
			regulator-always-on;
		};
	};
};

&cpu0 { cpu-supply = <&cpu_voltage>; };
&cpu1 { cpu-supply = <&cpu_voltage>; };
&cpu2 { cpu-supply = <&cpu_voltage>; };
&cpu3 { cpu-supply = <&cpu_voltage>; };

/* Verify one PM8916 voltage step before adding higher clocks. */
&cpu_opp_table {
	opp-200000000 { opp-microvolt = <1150000>; };
	opp-400000000 { opp-microvolt = <1150000>; };
	opp-800000000 { opp-microvolt = <1150000>; };
	opp-998400000 { opp-microvolt = <1162500>; };
};
''')
binding = kernel / 'Documentation/devicetree/bindings/soc/qcom/qcom,saw2.yaml'
text = binding.read_text()
entry = '          - qcom,msm8916-saw2-v3.0-cpu\n'
assert text.count(entry) == 1
binding.write_text(text.replace(entry, entry + '          - qcom,msm8916-saw2-v3.0-l2-regulator\n'))
print('Added shared L2 SAW regulator; top existing OPP uses one extra 12.5 mV step')
