import importlib.util
import json
import time
from pathlib import Path

p = Path(__file__).resolve().parent / 'probe-camera-exif-flash.py'
spec = importlib.util.spec_from_file_location('camera_exif_probe',p)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
probe.shell('am force-stop com.android.camera2; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA -n com.android.camera2/com.android.camera.CameraActivity')
time.sleep(7)
original = probe.panel()['flash_toggle_button']
switched = False
try:
    probe.shell('input tap 522 1040');switched=True;time.sleep(7)
    probe.panel()
    probe.shell('input tap 654 1040');time.sleep(1)
    result = probe.take('front')
    assert result['size']==(2552,1920) and result['flash']==0x20,result
    (p.parent/'camera-exif-front.json').write_text(json.dumps(result,indent=2))
finally:
    if switched:
        probe.panel();probe.shell('input tap 522 1040');time.sleep(7)
        probe.flash(original)
