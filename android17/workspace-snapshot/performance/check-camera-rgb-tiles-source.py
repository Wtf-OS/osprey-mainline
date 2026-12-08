from pathlib import Path
import subprocess
import tempfile

perf = Path(__file__).resolve().parent
root = Path('/home/debian/osprey-port/libcamera-osprey')
with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)
    for name in ['debayer_cpu.cpp', 'debayer_cpu.h']:
        file = temp / 'src/libcamera/software_isp' / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes((perf / ('worker-colour-before-' + name)).read_bytes())
    for patch, checkpoint in [('camera-worker-colour.patch', 'rgb-tiles-before-'),
                              ('camera-rgb-tiles.patch', 'raw10-restrict-before-'),
                              ('camera-raw10-restrict.patch', None)]:
        subprocess.run(['patch', '--batch', '--forward', '-p1', '-d', str(temp)],
                       input=(perf / patch).read_bytes(), check=True)
        for name in ['debayer_cpu.cpp', 'debayer_cpu.h']:
            rel = Path('src/libcamera/software_isp') / name
            expected = perf / (checkpoint + name) if checkpoint else root / rel
            assert (temp / rel).read_bytes() == expected.read_bytes(), name
assert (perf / 'continuous-af-before-simple.cpp').read_bytes() == (perf / 'capture-stage-before-simple.cpp').read_bytes()
with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)
    rel = Path('src/libcamera/pipeline/simple/simple.cpp')
    (temp / rel).parent.mkdir(parents=True)
    (temp / rel).write_bytes((perf / 'continuous-af-before-simple.cpp').read_bytes())
    subprocess.run(['patch', '--batch', '-p1', '-d', str(temp)],
                   input=(perf / 'camera-continuous-af-backend.patch').read_bytes(), check=True)
    assert (temp / rel).read_bytes() == (perf / 'camera-order-before-simple.cpp').read_bytes()
    subprocess.run(['patch', '--batch', '-p1', '-d', str(temp)],
                   input=(perf / 'camera-sensor-order.patch').read_bytes(), check=True)
    assert (temp / rel).read_bytes() == (perf / 'video-af-before-simple.cpp').read_bytes()
    subprocess.run(['patch', '--batch', '-p1', '-d', str(temp)],
                   input=(perf / 'camera-video-af-backend.patch').read_bytes(), check=True)
    assert (temp / rel).read_bytes() == (perf / 'af-prominence-before-simple.cpp').read_bytes()
    subprocess.run(['patch', '--batch', '-p1', '-d', str(temp)],
                   input=(perf / 'camera-af-local-prominence.patch').read_bytes(), check=True)
    assert (temp/'src/libcamera/pipeline/simple/simple.cpp').read_bytes()==(perf/'af-exposure-before-simple.cpp').read_bytes()
    subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-af-exposure-local-restart.patch')],cwd=temp,check=True)
    assert (temp/'src/libcamera/pipeline/simple/simple.cpp').read_bytes()==(perf/'lens-persistent-before-simple.cpp').read_bytes()
    subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-lens-persistent-backend.patch')],cwd=temp,check=True)
    subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-af-adjacent-window.patch')],cwd=temp,check=True)
    assert (temp / rel).read_bytes() == (root / rel).read_bytes()
assert (perf / 'jpeg-stripes-before-encoder_libjpeg.cpp').read_bytes() == (perf / 'capture-stage-before-encoder_libjpeg.cpp').read_bytes()
with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)
    for name in ['encoder_libjpeg.cpp', 'encoder_libjpeg.h']:
        destination = temp/'src/android/jpeg'/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((perf/('jpeg-stripes-before-'+name)).read_bytes())
    subprocess.run(['patch', '--batch', '-p1', '-i', str(perf/'camera-jpeg-stripes.patch')], cwd=temp, check=True)
    for name in ['encoder_libjpeg.cpp', 'encoder_libjpeg.h']:
        assert (temp/'src/android/jpeg'/name).read_bytes() == (root/'src/android/jpeg'/name).read_bytes(), name
print('Worker fix, RGB tiles, RAW10 qualifiers, removed diagnostics and CAF patch verified')
