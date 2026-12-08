from pathlib import Path

tree = Path('/home/debian/osprey-port/lineage/device/motorola/osprey')
overlay = tree / 'rro_overlays/OspreyMainlineFrameworkOverlay'
(overlay / 'res/values').mkdir(parents=True, exist_ok=True)
(overlay / 'Android.bp').write_text('''runtime_resource_overlay {
    name: "OspreyMainlineFrameworkOverlay",
    product_specific: true,
    certificate: "platform",
}
''')
(overlay / 'AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="org.wtfos.osprey.mainline.framework">
    <application android:hasCode="false" />
    <overlay android:targetPackage="android" android:isStatic="true" android:priority="1" />
</manifest>
''')
(overlay / 'res/values/config.xml').write_text('''<resources>
    <!-- Osprey has no physical navigation keys. -->
    <bool name="config_showNavigationBar">true</bool>
</resources>
''')
product = tree / 'device.mk'
text = product.read_text()
line = 'PRODUCT_PACKAGES += OspreyMainlineFrameworkOverlay\n'
if line not in text:
    product.write_text(text + '\n' + line)
