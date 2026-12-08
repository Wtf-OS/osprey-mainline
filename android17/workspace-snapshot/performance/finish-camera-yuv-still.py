import json,subprocess
from pathlib import Path
p=Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java')
s=p.read_text().replace('ImageFormat.RAW_SENSOR : ImageFormat.JPEG;', 'ImageFormat.RAW_SENSOR : ImageFormat.YUV_420_888;')
s=s.replace('                        Log.d(TAG, "Still metadata received");\n                        mCameraHandler.postDelayed(() -> mCaptureImageListener.onImageAvailable(mCaptureImageReader), 100);\n','')
s=s.replace('\n                        Log.d(TAG, "Still image received: " + (image != null));','')
p.write_text(s)
s=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/probe-camera-save.py').read_text()
exec(s[s.index('r=Path('):])
