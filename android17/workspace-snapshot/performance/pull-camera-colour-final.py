from pathlib import Path
import subprocess
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe';p=Path(__file__).resolve().parent
for name in ['IMG_20261014_205841.jpg','IMG_20261014_205845.jpg','IMG_20261014_205850.jpg','IMG_20261014_210017.jpg','IMG_20261014_210019.jpg','IMG_20261014_210022.jpg']:
 subprocess.run([adb,'-s','ZY2223C9DZ','pull','/sdcard/Pictures/'+name,str(p/name)],check=True,timeout=20)
