from pathlib import Path
import json
import subprocess
import time
import xml.etree.ElementTree as ET
from PIL import Image

perf = Path(__file__).resolve().parent
adb = r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
def shell(command):
    return subprocess.check_output([adb,'-s','ZY2223C9DZ','shell',command],timeout=30).decode()
def buttons():
    shell('uiautomator dump /data/local/tmp/camera-exif-ui.xml')
    tree = ET.fromstring(shell('cat /data/local/tmp/camera-exif-ui.xml'))
    return {n.attrib.get('resource-id','').split(':id/')[-1]:n.attrib.get('content-desc','') for n in tree.iter('node')}
def panel():
    state = buttons()
    if 'camera_toggle_button' not in state:
        shell('input tap 654 1040');time.sleep(1)
        state = buttons()
    assert 'camera_toggle_button' in state,state
    return state
def flash(target):
    state = panel()
    for attempt in range(4):
        assert 'flash_toggle_button' in state,state
        if state['flash_toggle_button'] == target:
            shell('input tap 654 1040');time.sleep(1)
            return
        shell('input tap 414 1040');time.sleep(1)
        state = buttons()
    raise AssertionError((target,state))
def take(label):
    before = set(shell('ls /sdcard/Pictures/IMG_*.jpg').splitlines())
    shell('input tap 360 1190')
    for attempt in range(20):
        time.sleep(1)
        files = sorted(set(shell('ls /sdcard/Pictures/IMG_*.jpg').splitlines())-before)
        if files:
            time.sleep(2)
            break
    assert len(files)==1,files
    dest = perf / ('photo-exif-'+label+'.jpg')
    subprocess.run([adb,'-s','ZY2223C9DZ','pull',files[0],str(dest)],check=True)
    with Image.open(dest) as im:
        im.load()
        exif = im.getexif().get_ifd(34665)
        result = {'path':files[0], 'size':im.size, 'flash':exif.get(37385), 'focal':str(exif.get(37386)), 'aperture':str(exif.get(33437))}
    print(label,result,flush=True)
    return result

if __name__ == '__main__':
    original = panel()['flash_toggle_button']
    results = {}
    try:
        flash('Lampa wyłączona');results['off']=take('off')
        assert results['off']['flash']==0x10,results
        flash('Lampa włączona');results['on']=take('on')
        assert results['on']['flash']==0x09,results
        flash('Lampa automatyczna');results['auto']=take('auto')
        assert results['auto']['flash'] in (0x18,0x19),results
    finally:
        flash(original)
        (perf / 'camera-exif-flash-photos.json').write_text(json.dumps(results,indent=2))
        (perf / 'camera-exif-flash-photos.log').write_text(shell('logcat -d'))
