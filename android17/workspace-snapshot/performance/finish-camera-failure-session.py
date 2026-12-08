from pathlib import Path
import subprocess
root=Path('/home/debian/osprey-port/lineage')
p=root/'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java'
s=p.read_text(); old='        if (capture.image != null) capture.image.close();\n        capture.parameters.callback.onPictureTakingFailed();'
assert s.count(old)==1
s=s.replace(old,'        if (capture.image != null) capture.image.close();\n        capture.session.cancel();\n        capture.parameters.callback.onPictureTakingFailed();');p.write_text(s)
t=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/check-camera-buffer-lost.py')
s=t.read_text().replace(' static class InFlightCapture { CaptureRequest request;', ' static class Session { int cancellations; void cancel(){cancellations++;} }\n static class InFlightCapture { Session session=new Session(); CaptureRequest request;')
s=s.replace('assert capture.image.closes==1 &&', 'assert capture.session.cancellations==1 && capture.image.closes==1 &&')
s=s.replace('c.onCaptureFailed(null,first,null);assert c.restores==1;', 'c.onCaptureFailed(null,first,null);assert c.restores==1 && capture.session.cancellations==1;')
t.write_text(s)
subprocess.run(['python3',str(t)],check=True)
b=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/finish-camera-jpeg-metadata.py').read_text()
exec('from pathlib import Path\nimport json,subprocess,zipfile,shutil\nroot=Path("/home/debian/osprey-port/lineage")\n'+b[b.index('commands = json.loads'):])
