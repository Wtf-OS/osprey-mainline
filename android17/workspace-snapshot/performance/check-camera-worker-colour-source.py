from pathlib import Path
import subprocess
import tempfile

perf = Path(__file__).resolve().parent
root = Path('/home/debian/osprey-port/libcamera-osprey')
old_check = (perf / 'check-camera-colour-final-source.py').read_text()
anchor = 'assert target.read_bytes()==p.read_bytes()'
assert old_check.count(anchor) == 1
old_check = old_check.replace(anchor, "assert target.read_bytes()==(perf/'worker-colour-before-debayer_cpu.cpp').read_bytes()")
exec(compile(old_check, 'check-camera-colour-final-source.py', 'exec'))
with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)
    for name in ['debayer_cpu.cpp', 'debayer_cpu.h']:
        file = temp / 'src/libcamera/software_isp' / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes((perf / ('worker-colour-before-' + name)).read_bytes())
    subprocess.run(['patch', '--batch', '--forward', '-p1', '-d', str(temp)],
                   input=(perf / 'camera-worker-colour.patch').read_bytes(), check=True)
    for name in ['debayer_cpu.cpp', 'debayer_cpu.h']:
        rel = Path('src/libcamera/software_isp') / name
        assert (temp / rel).read_bytes() == (root / rel).read_bytes(), name
print('Worker colour patch reconstruction, previous colour fix and diagnostic removal match source')
