from pathlib import Path

root = Path.home() / 'osprey-port/linux-mainline-osprey'

def replace(path, old, new):
    file = root / path
    text = file.read_text()
    assert text.count(old) == 1, (path, old)
    file.write_text(text.replace(old, new))

replace('drivers/soc/qcom/spm.c',
        '\tvoid __iomem *reg_base;\n',
        '\tvoid __iomem *reg_base;\n\tvoid __iomem *mem_acc;\n\tu32 mem_acc_high;\n')
replace('drivers/soc/qcom/spm.c',
        '\tu32 selector = drv->volt_sel;\n',
        '\tu32 selector = drv->volt_sel;\n\tu32 acc = selector >= 70 ? drv->mem_acc_high : 0x100;\n')
replace('drivers/soc/qcom/spm.c',
        '\tif ((spm_register_read(drv, SPM_REG_PMIC_STS) & 0xff) == selector)\n\t\treturn;\n',
        '''\t/* Donor order: lower ACC before voltage; raise it after voltage settles. */
\tif (drv->mem_acc && selector < 70) {
\t\twritel((readl(drv->mem_acc) & ~0x1ff) | acc, drv->mem_acc);
\t\treadl(drv->mem_acc);
\t}
\tif ((spm_register_read(drv, SPM_REG_PMIC_STS) & 0xff) == selector)
\t\tgoto update_acc;
''')
replace('drivers/soc/qcom/spm.c',
        '\t\t\t\tselector, status);\n}',
        '''\t\t\t\tselector, status);
update_acc:
\tif (!drv->voltage_error && drv->mem_acc && selector >= 70) {
\t\twritel((readl(drv->mem_acc) & ~0x1ff) | acc, drv->mem_acc);
\t\treadl(drv->mem_acc);
\t}
}''')
replace('drivers/soc/qcom/spm.c',
        '\tif (drv->reg_data->voltage_only)\n\t\treturn spm_register_regulator(&pdev->dev, drv);',
        '''\tif (drv->reg_data->voltage_only) {
\t\tif (platform_get_resource(pdev, IORESOURCE_MEM, 1)) {
\t\t\tdrv->mem_acc = devm_platform_ioremap_resource(pdev, 1);
\t\t\tif (IS_ERR(drv->mem_acc))
\t\t\t\treturn PTR_ERR(drv->mem_acc);
\t\t\tif (of_property_read_u32(pdev->dev.of_node,
\t\t\t\t\t"qcom,mem-acc-high-value", &drv->mem_acc_high) ||
\t\t\t    (drv->mem_acc_high != 0x100 && drv->mem_acc_high != 0x101))
\t\t\t\treturn -EINVAL;
\t\t}
\t\treturn spm_register_regulator(&pdev->dev, drv);
\t}''')
dt = 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dts'
replace(dt, 'reg = <0x0b012000 0x1000>;', '''reg = <0x0b012000 0x1000>, <0x01946000 0x4>;
\t\t/* This phone's raw fuse row 0 bit 52 is clear: use the normal ACC map. */
\t\tqcom,mem-acc-high-value = <0x101>;
\t\tpower-domains = <&rpmpd RPMPD_VDDMX_AO>;
\t\t/* shortcut: hold active MX high until a bin-aware CPR driver handles votes. */
\t\trequired-opps = <&rpmpd_opp_super_turbo>;''')
replace(dt, 'regulator-max-microvolt = <1162500>;', 'regulator-max-microvolt = <1250000>;')
replace(dt, '/* Verify one PM8916 voltage step before adding higher clocks. */',
        '/* Open-loop voltage plan for the verified speed-bin-2 osprey. */')
replace(dt, 'opp-998400000 { opp-microvolt = <1162500>; };', '''opp-998400000 { opp-microvolt = <1250000>; };
\t/* Open-loop high-corner voltage from this speed-bin-2 phone's donor CPR. */
\topp-1209600000 {
\t\topp-hz = /bits/ 64 <1209600000>;
\t\topp-microvolt = <1250000>;
\t};''')
binding = 'Documentation/devicetree/bindings/soc/qcom/qcom,saw2.yaml'
replace(binding, 'Base address and size of the alias register region',
        'Base address and size of the alias or memory ACC register region')
replace(binding, '  regulator:\n', '''  power-domains:
    maxItems: 1

  required-opps:
    maxItems: 1

  qcom,mem-acc-high-value:
    $ref: /schemas/types.yaml#/definitions/uint32
    enum: [256, 257]
    description: Fuse-selected L1 memory ACC value for the high CPU corner

  regulator:
''')
print('Enabled 1209.6 MHz, 1.25 V, memory ACC sequencing and active-only MX vote')
