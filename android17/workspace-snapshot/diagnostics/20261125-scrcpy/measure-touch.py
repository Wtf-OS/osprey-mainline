"""Measure scrcpy latency from an injected touch to the first changed video frame.

Usage: python measure-touch.py LABEL spot|shade [trace] [server options...]

The touch goes through the scrcpy control socket, like a real scrcpy session.
spot  - pointer_location overlay (system_server): input -> draw -> capture -> Venus.
shade - swipe down from the status bar: adds SystemUI work.
trace - also record atrace for the device-side breakdown (see analyze-touch.py).
"""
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
serial = 'ZY2223C9DZ'
server = Path(shutil.which('scrcpy')).resolve().with_name('scrcpy-server')
remote = '/data/local/tmp/osprey-latency-server.jar'
folder = Path(__file__).parent
clock = time.perf_counter
DOWN, UP, MOVE = 0, 1, 2
CATEGORIES = 'input view gfx video sched freq'


def run(*args):
    return subprocess.check_output([str(adb), '-s', serial, *args], text=True).strip()


def touch(control, action, x, y, width, height):
    # scrcpy ControlMessage INJECT_TOUCH_EVENT (type 2), 32 bytes, big endian.
    pressure = 0 if action == UP else 0xFFFF
    message = struct.pack('>BBqiiHHHii', 2, action, 0, x, y, width, height, pressure, 0, 0)
    sent = clock()
    control.sendall(message)
    return sent


def device_uptime_offset(samples=15):
    """Return (device CLOCK_MONOTONIC - host clock) bounded by the best adb round trip."""
    best = None
    for _ in range(samples):
        before = clock()
        value = float(run('shell', 'cat', '/proc/uptime').split()[0])
        after = clock()
        if best is None or after - before < best[0]:
            best = (after - before, value - (before + after) / 2)
    return {'rtt': best[0], 'offset': best[1]}


def gestures(mode, control, width, height, stop, log, start):
    if stop.wait(1.5):
        return
    for index in range(8):
        if mode == 'spot':
            x, y = width // 2, height // 2 + (index % 2) * 120
            down = touch(control, DOWN, x, y, width, height)
            if stop.wait(0.35):
                return
            up = touch(control, UP, x, y, width, height)
            log.append({'kind': 'spot', 'x': x, 'y': y,
                        'down': down - start, 'up': up - start})
            if stop.wait(1.3):
                return
        else:
            x = width // 2
            moves = []
            down = touch(control, DOWN, x, 4, width, height)
            for step in range(1, 13):
                time.sleep(0.016)
                moves.append(touch(control, MOVE, x, 4 + step * 55, width, height) - start)
            up = touch(control, UP, x, 4 + 12 * 55, width, height)
            log.append({'kind': 'shade', 'x': x, 'y': 4,
                        'down': down - start, 'moves': moves, 'up': up - start})
            if stop.wait(1.4):
                return
            run('shell', 'cmd', 'statusbar', 'collapse')
            if stop.wait(2.5):
                return
    stop.set()


def measure(label, mode, traced, options):
    audio_enabled = 'audio=false' not in options
    options = [option for option in options if not option.startswith('audio=')]
    scid = secrets.token_hex(3).zfill(8)
    port = int(run('forward', 'tcp:0', f'localabstract:scrcpy_{scid}'))
    # Injected touches never draw show_touches spots; pointer_location sees every event.
    touches_before = run('shell', 'settings', 'get', 'system', 'pointer_location')
    run('shell', 'settings', 'put', 'system', 'pointer_location', '1' if mode == 'spot' else '0')
    if traced:
        run('shell', 'atrace', '--async_start', '-b', '4096', *CATEGORIES.split())
    sync_before = device_uptime_offset()
    proc = subprocess.Popen([str(adb), '-s', serial, 'shell', f'CLASSPATH={remote}',
        'app_process', '/', 'com.genymobile.scrcpy.Server', '4.1', f'scid={scid}',
        'tunnel_forward=true', f'audio={str(audio_enabled).lower()}', 'control=true',
        'clipboard_autosync=false', 'send_device_meta=false', 'send_dummy_byte=true',
        'cleanup=false', *options],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    stop = threading.Event()
    sockets = []
    frames = []
    capture = bytearray()
    log = []
    start = clock()
    try:
        for _ in range(100):
            video = socket.create_connection(('127.0.0.1', port), timeout=3)
            if video.recv(1) == b'\0':
                break
            video.close()
            time.sleep(0.1)
        else:
            raise RuntimeError('No scrcpy socket')
        sockets.append(video)
        if audio_enabled:
            sockets.append(socket.create_connection(('127.0.0.1', port), timeout=3))
        control = socket.create_connection(('127.0.0.1', port), timeout=3)
        control.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sockets.append(control)

        def drain(sock):
            try:
                while not stop.is_set() and sock.recv(16384):
                    pass
            except OSError:
                pass

        for sock in sockets[1:]:
            threading.Thread(target=drain, args=(sock,), daemon=True).start()

        video.settimeout(6)
        stream = video.makefile('rb')
        codec, session, width, height = struct.unpack('>4sIII', stream.read(16))
        assert codec == b'h264' and 0 < width < 2048 and 0 < height < 2048
        print(label, mode, width, height, flush=True)
        start = clock()
        worker = threading.Thread(target=gestures,
                                  args=(mode, control, width, height, stop, log, start),
                                  daemon=True)
        worker.start()
        cutoff = start + 45
        while not stop.is_set() and clock() < cutoff:
            pts, size = struct.unpack('>QI', stream.read(12))
            if pts & (1 << 63):
                capture.extend(stream.read(size))
                continue
            assert 0 < size < 8_000_000
            packet = stream.read(size)
            assert len(packet) == size
            capture.extend(packet)
            frames.append({'host': clock() - start, 'pts': (pts & ((1 << 61) - 1)) / 1e6,
                           'key': bool(pts & (1 << 62)), 'size': size})
        worker.join(timeout=3)
    finally:
        stop.set()
        for sock in sockets:
            sock.close()
        try:
            output = proc.communicate(timeout=4)[0]
        except subprocess.TimeoutExpired:
            proc.terminate()
            output = proc.communicate(timeout=5)[0]
        print(output.decode(errors='replace')[-800:], flush=True)
        run('forward', '--remove', f'tcp:{port}')
        run('shell', 'cmd', 'statusbar', 'collapse')
        run('shell', 'settings', 'put', 'system', 'pointer_location',
            touches_before if touches_before in ('0', '1') else '0')
        sync_after = device_uptime_offset()
        if traced:
            run('shell', 'atrace', '--async_stop', '-o', f'/data/local/tmp/{label}-trace.txt')
            run('pull', f'/data/local/tmp/{label}-trace.txt', str(folder / f'{label}-trace.txt'))
            run('shell', 'rm', '-f', f'/data/local/tmp/{label}-trace.txt')
    (folder / f'{label}.h264').write_bytes(capture)
    (folder / f'{label}.json').write_text(json.dumps({
        'mode': mode, 'width': width, 'height': height, 'start': start,
        'sync': [sync_before, sync_after], 'touches': log, 'frames': frames,
        'options': options, 'audio': audio_enabled, 'traced': traced,
    }, indent=1))
    print('saved', label, len(frames), 'frames', len(log), 'gestures', flush=True)


run('push', str(server), remote)
run('shell', 'input', 'keyevent', 'KEYCODE_WAKEUP')
run('shell', 'wm', 'dismiss-keyguard')  # swipe-only keyguard after reboots
time.sleep(1)
run('shell', 'input', 'keyevent', 'KEYCODE_HOME')
try:
    label, mode = sys.argv[1], sys.argv[2]
    rest = sys.argv[3:]
    traced = 'trace' in rest
    measure(label, mode, traced, [option for option in rest if option != 'trace'])
finally:
    run('shell', 'rm', '-f', remote)
