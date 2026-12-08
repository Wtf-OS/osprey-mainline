from pathlib import Path
p=Path('/home/debian/osprey-port/linux-mainline-osprey/arch/arm64/boot/dts/qcom/msm8916-motorola-osprey.dts')
for i,l in enumerate(p.read_text().splitlines()):
 if any(x in l.lower() for x in ['lens','dw97','ad58','actuator']):print(i+1,l)
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/camera_lens.cpp')
print(p.read_text()[-6000:])
