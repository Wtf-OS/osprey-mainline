from pathlib import Path
import os
import subprocess
import zipfile

root = Path(__file__).resolve().parent
sdk = Path('C:/Users/mrtol/AppData/Local/Android/Sdk')
tools = sdk/'build-tools/37.0.0'
platform = sdk/'platforms/android-37.0/android.jar'
classes = root/'probe-classes'
dex = root/'probe-dex'
classes.mkdir(exist_ok=True)
dex.mkdir(exist_ok=True)
def run(args): subprocess.run([str(a) for a in args], check=True)
run(['javac', '--release', '8', '-classpath', platform, '-d', classes, root/'BleProbe.java'])
run([tools/'aapt.exe', 'package', '-f', '-M', root/'AndroidManifest.xml', '-I', platform, '-F', root/'probe-unsigned.apk'])
run(['cmd', '/c', tools/'d8.bat', '--lib', platform, '--output', dex, *classes.rglob('*.class')])
assert (dex/'classes.dex').is_file()
with zipfile.ZipFile(root/'probe-unsigned.apk', 'a') as archive:
    archive.write(dex/'classes.dex', 'classes.dex')
key = root/'probe-key.jks'
if not key.exists():
    run(['keytool', '-genkeypair', '-keystore', key, '-storepass', 'android', '-keypass', 'android',
         '-alias', 'probe', '-keyalg', 'RSA', '-validity', '365', '-dname', 'CN=Osprey Diagnostic'])
run(['cmd', '/c', tools/'apksigner.bat', 'sign', '--ks', key, '--ks-pass', 'pass:android',
     '--out', root/'ble-probe.apk', root/'probe-unsigned.apk'])
assert (root/'ble-probe.apk').stat().st_size > 0
