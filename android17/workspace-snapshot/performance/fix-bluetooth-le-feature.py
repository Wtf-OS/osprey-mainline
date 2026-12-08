"""Declare the controller's BLE API support in the mainline product."""
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path.home()/'osprey-port/lineage'
product = root/'device/motorola/msm8916-common/mainline.mk'
text = product.read_text()
old = '    frameworks/native/data/etc/android.hardware.bluetooth.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.bluetooth.xml'
new = old + ' \\\n    frameworks/native/data/etc/android.hardware.bluetooth_le.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.bluetooth_le.xml'
assert text.count(old) == 1 and 'android.hardware.bluetooth_le.xml' not in text
declaration = ET.parse(root/'frameworks/native/data/etc/android.hardware.bluetooth_le.xml')
assert declaration.find('feature').get('name') == 'android.hardware.bluetooth_le'
product.write_text(text.replace(old, new))
print('Added the standard BLE feature declaration')
