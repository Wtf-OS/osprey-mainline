"""Measure when scrcpy video packets arrive, before desktop decoding."""
import json
from pathlib import Path
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time

adb = Path('C:/Users/mrtol/AppData/Local/Android/Sdk/platform-tools/adb.exe')
server = Path(shutil.which('scrcpy')).resolve().with_name('scrcpy-server')
remote = '/data/local/tmp/osprey-latency-server.jar'

def run(*args):
    return subprocess.check_output([str(adb), '-s', 'ZY2223C9DZ', *args], text=True).strip()

def measure(label, *options):
    audio_enabled = 'audio=true' in options
    scid = secrets.token_hex(3).zfill(8)
    port = int(run('forward', 'tcp:0', f'localabstract:scrcpy_{scid}'))
    proc = subprocess.Popen([str(adb), '-s', 'ZY2223C9DZ', 'shell', f'CLASSPATH={remote}',
        'app_process', '/', 'com.genymobile.scrcpy.Server', '4.1', f'scid={scid}',
        'tunnel_forward=true', f'audio={str(audio_enabled).lower()}', 'control=false',
        'send_device_meta=false', 'send_dummy_byte=true', 'cleanup=false',
        *(option for option in options if option != 'audio=true')],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    stop = threading.Event()
    worker = None
    events = []
    capture = bytearray()
    capture_start = time.monotonic()
    audio = None
    try:
        def exercise():
            for action in ['expand-notifications', 'collapse'] * 4:
                if stop.wait(1.6):
                    break
                start = time.monotonic()
                run('shell', 'cmd', 'statusbar', action)
                events.append((action, start - capture_start, time.monotonic() - capture_start))

        samples = []
        for _ in range(100):
            sock = socket.create_connection(('127.0.0.1', port), timeout=3)
            if sock.recv(1) == b'\0':
                break
            sock.close()
            time.sleep(0.1)
        else:
            raise RuntimeError('No scrcpy socket')
        if audio_enabled:
            audio = socket.create_connection(('127.0.0.1', port), timeout=3)

            def drain_audio():
                try:
                    while not stop.is_set() and audio.recv(16384):
                        pass
                except OSError:
                    pass

            threading.Thread(target=drain_audio, daemon=True).start()
        sock.settimeout(6)
        stream = sock.makefile('rb')
        info = stream.read(16)
        codec, session, width, height = struct.unpack('>4sIII', info)
        assert codec == b'h264' and 0 < width < 2048 and 0 < height < 2048, info
        print(label, width, height, flush=True)
        capture_start = time.monotonic()
        cutoff = capture_start + 16
        worker = threading.Thread(target=exercise, daemon=True)
        worker.start()
        with sock, stream:
            while time.monotonic() < cutoff:
                pts, size = struct.unpack('>QI', stream.read(12))
                if pts & (1 << 63):
                    continue
                assert 0 < size < 8_000_000
                packet = stream.read(size)
                assert len(packet) == size
                capture.extend(packet)
                if not pts & (1 << 62):
                    samples.append((time.monotonic(), (pts & ((1 << 61) - 1)) / 1e6))
        ages = [host - pts for host, pts in samples]
        assert len(ages) > 4
        print(label, 'frames', len(ages), 'span', round(samples[-1][1]-samples[0][1], 2),
              'age min', round(min(ages), 3),
              'age median', round(sorted(ages)[len(ages)//2], 3),
              'age p95', round(sorted(ages)[int(len(ages)*0.95)], 3),
              'age peak above min', round(max(ages)-min(ages), 3), flush=True)
        folder = Path(__file__).parent
        (folder / f'{label}.h264').write_bytes(capture)
        (folder / f'{label}.json').write_text(json.dumps({
            'frames': [(host - capture_start, pts) for host, pts in samples],
            'events': events,
        }))
    finally:
        stop.set()
        if audio:
            audio.close()
        if worker:
            worker.join(timeout=2)
        try:
            output = proc.communicate(timeout=4)[0]
        except subprocess.TimeoutExpired:
            proc.terminate()
            output = proc.communicate(timeout=5)[0]
        print(output.decode(errors='replace')[-1500:], flush=True)
        run('forward', '--remove', f'tcp:{port}')
        run('shell', 'cmd', 'statusbar', 'collapse')

run('push', str(server), remote)
run('shell', 'input', 'keyevent', 'KEYCODE_WAKEUP')
try:
    label = sys.argv[1] if len(sys.argv) > 1 else 'Venus'
    options = sys.argv[2:]
    if not label.startswith('Default'):
        options.append('video_encoder=c2.android.avc.encoder' if label.startswith('CPU')
                       else 'video_encoder=c2.v4l2.avc.encoder')
    measure(label, *options)
finally:
    run('shell', 'rm', '-f', remote)
