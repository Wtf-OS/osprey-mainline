from pathlib import Path
root=Path.home()/'osprey-port/lineage'
d=root/'device/motorola/msm8916-common'
bp=d/'Android.bp'
s=bp.read_text()
if '"mainline-modem"' not in s:
    assert '"light",' in s
    bp.write_text(s.replace('"light",', '"light",\n     "mainline-modem",'))
bp=d/'mainline-modem/Android.bp'
s=bp.read_text()
if 'subdirs' not in s:
    bp.write_text('subdirs = ["radio"]\n\n'+s)
mk=d/'mainline.mk'
s=mk.read_text()
line='\nPRODUCT_PACKAGES += android.hardware.radio-service.osprey\nPRODUCT_COPY_FILES += frameworks/native/data/etc/android.hardware.telephony.radio.access.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.telephony.radio.access.xml\n'
if line not in s:
    mk.write_text(s+line)
