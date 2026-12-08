from pathlib import Path
import xml.etree.ElementTree as ET
p=Path(__file__).parent
root=Path('/home/debian/osprey-port')
f=root/'lineage/device/motorola/osprey/rro_overlays/OspreyMainlineFrameworkOverlay/res/values/config.xml'
r=ET.parse(f).getroot()
if r.find("bool[@name='config_automatic_brightness_available']") is None:
    ET.SubElement(r,'bool',name='config_automatic_brightness_available').text='true'
old=ET.parse(p.parents[1]/'device/motorola/msm8916-common/overlay/frameworks/base/core/res/res/values/config.xml').getroot()
for name in ('config_autoBrightnessLevels','config_autoBrightnessLcdBacklightValues'):
    n=old.find(f"integer-array[@name='{name}']")
    assert n is not None
    if r.find(f"integer-array[@name='{name}']") is None:r.append(n)
assert len(r.find("integer-array[@name='config_autoBrightnessLevels']"))+1 == len(r.find("integer-array[@name='config_autoBrightnessLcdBacklightValues']"))
ET.indent(r)
f.write_text(ET.tostring(r,encoding='unicode')+'\n')
f=root/'linux-mainline-osprey/arch/arm64/boot/dts/qcom/msm8916-motorola-osprey.dts'
s=f.read_text();old='&blsp_i2c6 {\n\t/* magnetometer@c */\n};'
new='''&blsp_i2c6 {
    status = "okay";
    magnetometer@c {
        compatible = "asahi-kasei,ak09912";
        reg = <0x0c>;
        reset-gpios = <&tlmm 90 GPIO_ACTIVE_LOW>;
        interrupts-extended = <&tlmm 50 IRQ_TYPE_EDGE_RISING>;
        vdd-supply = <&pm8916_l17>;
        vid-supply = <&pm8916_l6>;
        mount-matrix = "-1", "0", "0", "0", "1", "0", "0", "0", "-1";
    };
};'''
assert old in s;s=s.replace(old,new);f.write_text(s)
