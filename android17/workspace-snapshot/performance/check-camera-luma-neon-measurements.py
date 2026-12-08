from pathlib import Path
import re,json,statistics,subprocess
perf=Path(__file__).resolve().parent
result={}
for variant in ['before','after']:
 s=(perf/f'camera-luma-neon-{variant}.log').read_text()
 result[variant]={}
 for key,pattern in [('raw_us',r'raw_us=(\d+)'),('isp_us',r'total_us=(\d+)'),('jpeg_us',r'encode_us=(\d+)'),('thumbnail_us',r'metadata_thumbnail_us=(\d+)'),('ready_ms',r'Preview session ready after capture in (\d+) ms')]:
  values=[int(v) for v in re.findall(pattern,s)];assert len(values)==3,(variant,key,len(values));result[variant][key]={'values':values,'median':statistics.median(values)}
(perf/'camera-luma-neon-measurements.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
for rel,expected in json.loads((perf/'camera-luma-neon-runtime-hashes.json').read_text()).items():
 remote='/vendor/'+('lib/hw/libcamera-hal.so' if rel=='lib/libcamera-hal.so' else rel)
 actual=subprocess.check_output([adb,'-s','ZY2223C9DZ','shell','sha256sum '+remote],timeout=20).decode().split()[0];assert actual==expected,rel
print('Six final native hashes match product/stage')
