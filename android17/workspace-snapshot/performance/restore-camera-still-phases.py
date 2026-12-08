from pathlib import Path
import tempfile,subprocess
perf=Path(__file__).resolve().parent;p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
baseline=(perf/'debayer-before-still-phase-profile.cpp').read_bytes()
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)/'src/libcamera/software_isp/debayer_cpu.cpp';t.parent.mkdir(parents=True);t.write_bytes(baseline)
 subprocess.run(['patch','-p1','-i',str(perf/'camera-still-phases-diagnostic.patch')],cwd=tmp,check=True)
 assert t.read_bytes()==p.read_bytes(),'Source changed; refuse to overwrite'
p.write_bytes(baseline)
print('Temporary still phase timing removed exactly; previous production source restored')
