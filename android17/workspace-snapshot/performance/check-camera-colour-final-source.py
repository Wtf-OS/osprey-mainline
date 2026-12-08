from pathlib import Path
import tempfile
root=Path('/home/debian/osprey-port/libcamera-osprey')
perf=Path(__file__).resolve().parent
p=root/'src/libcamera/software_isp/debayer_cpu.cpp'
with tempfile.TemporaryDirectory() as directory:
 tmp=Path(directory);target=tmp/'debayer_cpu.cpp';artifacts=tmp/'perf';artifacts.mkdir()
 target.write_bytes((perf/'debayer-before-colour-fused.cpp').read_bytes())
 (artifacts/'camera-colour-nv12-fused.inc').write_bytes((perf/'camera-colour-nv12-fused.inc').read_bytes())
 code=(perf/'apply-camera-colour-nv12-fused.py').read_text().replace("'/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp'",repr(str(target))).replace('perf=Path(__file__).resolve().parent','perf=Path('+repr(str(artifacts))+')')
 exec(compile(code,'apply-camera-colour-nv12-fused.py','exec'),{'__file__':str(perf/'apply-camera-colour-nv12-fused.py')})
 assert target.read_bytes()==p.read_bytes()
 assert (artifacts/'camera-colour-nv12-fused.patch').read_bytes()==(perf/'camera-colour-nv12-fused.patch').read_bytes()
for rel,check in [('src/libcamera/software_isp/benchmark.cpp','benchmark-before-colour-cpu.cpp'),('include/libcamera/internal/software_isp/benchmark.h','benchmark-before-colour-cpu.h')]:
 assert (root/rel).read_bytes()==(perf/check).read_bytes(),rel
print('Final colour source/patch reconstruction and exact diagnostic removal verified.')
