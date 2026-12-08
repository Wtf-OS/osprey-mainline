from pathlib import Path
import subprocess,json
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
perf=Path(__file__).resolve().parent
names=['IMG_20261014_174719.jpg','IMG_20261014_174724.jpg','IMG_20261014_174729.jpg','IMG_20261014_174810.jpg','IMG_20261014_174812.jpg','IMG_20261014_174815.jpg']
for name in names:
 subprocess.run([adb,'-s','ZY2223C9DZ','pull','/sdcard/Pictures/'+name,str(perf/name)],check=True,timeout=25)
