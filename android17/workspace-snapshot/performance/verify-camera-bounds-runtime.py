from pathlib import Path
import subprocess,json,hashlib
perf=Path(__file__).resolve().parent
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
def run(*args): return subprocess.check_output([adb,'-s','ZY2223C9DZ',*args],timeout=25).decode().strip()
h=json.loads((perf/'camera-jpeg-bounds-runtime-hashes.json').read_text())
for rel,expected in h.items():
 if rel=='Camera2.apk':
  remote=run('shell','pm path com.android.camera2').splitlines()[0].removeprefix('package:')
 else: remote='/vendor/'+('lib/hw/libcamera-hal.so' if rel=='lib/libcamera-hal.so' else rel)
 actual=run('shell','sha256sum '+remote).split()[0]
 assert actual==expected,(remote,actual,expected)
print('All six native runtime hashes and installed Camera2 APK match product')
print(run('shell','getenforce; mount | grep " / "; df -h /data'))
for name in ['IMG_20261014_173403.jpg','IMG_20261014_173408.jpg','IMG_20261014_173714.jpg','IMG_20261014_173718.jpg','IMG_20261014_173723.jpg']:
 subprocess.run([adb,'-s','ZY2223C9DZ','pull','/sdcard/Pictures/'+name,str(perf/name)],check=True,timeout=25)
