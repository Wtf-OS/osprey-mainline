from pathlib import Path
import hashlib,json,subprocess,sys
perf=Path(__file__).resolve().parent
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
hashes=json.loads((perf/(sys.argv[1] if len(sys.argv)>1 else 'camera-fps-controls-runtime-hashes.json')).read_text())
product_paths=[]
for rel,expected in hashes.items():
 assert hashlib.sha256((perf/'camera-runtime-preview'/rel).read_bytes()).hexdigest()==expected,rel
 remote='/vendor/'+('lib/hw/libcamera-hal.so' if rel=='lib/libcamera-hal.so' else rel)
 actual=subprocess.check_output([adb,'-s','ZY2223C9DZ','shell','sha256sum '+remote],timeout=20).decode().split()[0];assert actual==expected,rel
 product_paths.append('/home/debian/osprey-port/lineage/out/target/product/osprey/system'+remote)
rows=subprocess.check_output(['wsl','-d','Debian','--','sha256sum',*product_paths],timeout=30).decode().splitlines()
assert len(rows)==len(hashes)
for row,path,expected in zip(rows,product_paths,hashes.values()):
 digest,actual_path=row.split();assert actual_path==path and digest==expected,path
print('Six final camera hashes match staged/product runtime')

