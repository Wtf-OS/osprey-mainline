from pathlib import Path
import shutil

p = Path(__file__).resolve().parent
d = Path.home()/'osprey-port/lineage/device/motorola/msm8916-common/mainline-modem'
(d/'firmware').mkdir(exist_ok=True)
for f in (p/'firmware').iterdir():
    shutil.copy2(f, d/'firmware'/f.name)
mk = d.parent/'mainline.mk'
s = mk.read_text().replace('\nPRODUCT_COPY_FILES += \n', '\n')
line = '\nPRODUCT_COPY_FILES += $(foreach f,$(wildcard device/motorola/msm8916-common/mainline-modem/firmware/*),$(f):$(TARGET_COPY_OUT_VENDOR)/firmware/$(notdir $(f)))\n'
if line not in s:
    mk.write_text(s + line)
