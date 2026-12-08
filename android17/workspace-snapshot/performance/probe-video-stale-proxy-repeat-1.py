from pathlib import Path
import json
import subprocess
import time

perf = Path(__file__).resolve().parent
adb = r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
def shell(command):
    return subprocess.check_output([adb,'-s','ZY2223C9DZ','shell',command],timeout=30).decode()

before = set(shell('ls /sdcard/Movies/VID_*.mp4').splitlines())
shell('am force-stop com.android.camera2; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.VIDEO_CAMERA -n com.android.camera2/com.android.camera.CameraActivity')
time.sleep(8)
shell('input tap 360 1190')
time.sleep(3)
shell('input keyevent KEYCODE_BACK')
new = []
for attempt in range(15):
    time.sleep(1)
    new = sorted(set(shell('ls /sdcard/Movies/VID_*.mp4').splitlines()) - before)
    if new:
        break
assert len(new) == 1, new
dest = perf / 'video-video-stale-proxy-repeat-1.mp4'
subprocess.run([adb,'-s','ZY2223C9DZ','pull',new[0],str(dest)],check=True)
log = shell('logcat -d')
(perf / 'camera-video-stale-proxy-repeat-1-video.log').write_text(log)
info = json.loads(subprocess.check_output([r'C:\ffmpeg\bin\ffprobe.exe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=width,height,duration,nb_read_frames,r_frame_rate,avg_frame_rate','-of','json',str(dest)]))
(perf / 'camera-video-stale-proxy-repeat-1-video.json').write_text(json.dumps({'phone_file':new[0],**info},indent=2))
print(info)
subprocess.run([r'C:\ffmpeg\bin\ffmpeg.exe','-v','error','-i',str(dest),'-map','0:v:0','-enc_time_base','demux','-fps_mode','passthrough','-f','null','-'],check=True)
