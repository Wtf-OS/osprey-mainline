from pathlib import Path
import tempfile
perf=Path(__file__).resolve().parent
actual=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)/'libcamera';dest=root/'src/libcamera/pipeline/simple/simple.cpp';dest.parent.mkdir(parents=True)
 stage=Path(tmp)/'artifacts';stage.mkdir()
 dest.write_text((perf/'simple-before-local-af.cpp').read_text())
 for script in ['fix-camera-local-af.py','fix-camera-af-scan-window.py','fix-camera-af-reopen.py']:
  code=(perf/script).read_text().replace("'/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp'",repr(str(dest))).replace("'/home/debian/osprey-port/libcamera-osprey'",repr(str(root))).replace('perf=Path(__file__).resolve().parent','perf=Path('+repr(str(stage))+')')
  exec(compile(code,script,'exec'),{'__file__':str(perf/script)})
 import subprocess
 subprocess.run(['patch','-p1','-i',str(perf/'camera-af-brightness.patch')],cwd=root,check=True)
 assert dest.read_bytes()==(perf/'continuous-af-before-simple.cpp').read_bytes()
 subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-continuous-af-backend.patch')],cwd=root,check=True)
 assert dest.read_bytes()==(perf/'camera-order-before-simple.cpp').read_bytes()
 subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-sensor-order.patch')],cwd=root,check=True)
 assert dest.read_bytes()==(perf/'video-af-before-simple.cpp').read_bytes()
 subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-video-af-backend.patch')],cwd=root,check=True)
 assert dest.read_bytes()==(perf/'af-prominence-before-simple.cpp').read_bytes()
 subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-af-local-prominence.patch')],cwd=root,check=True)
 assert (root/'src/libcamera/pipeline/simple/simple.cpp').read_bytes()==(perf/'af-exposure-before-simple.cpp').read_bytes()
 subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-af-exposure-local-restart.patch')],cwd=root,check=True)
 assert (root/'src/libcamera/pipeline/simple/simple.cpp').read_bytes()==(perf/'lens-persistent-before-simple.cpp').read_bytes()
 subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-lens-persistent-backend.patch')],cwd=root,check=True)
 subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-af-adjacent-window.patch')],cwd=root,check=True)
 assert dest.read_bytes()==actual.read_bytes()
 assert (stage/'camera-local-af.patch').read_bytes()==(perf/'camera-local-af.patch').read_bytes()
 assert (stage/'camera-af-reopen.patch').read_bytes()==(perf/'camera-af-reopen.patch').read_bytes()
print('Reconstruction helpers reproduce current source and both AF patches exactly.')
