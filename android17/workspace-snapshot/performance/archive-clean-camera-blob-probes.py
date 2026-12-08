from pathlib import Path
import hashlib
import json
import re
import shlex
import subprocess

perf = Path(__file__).resolve().parent
adb = r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
args = [adb, '-s', 'ZY2223C9DZ']
def shell(command):
    return subprocess.check_output(args + ['shell', command], text=True, stderr=subprocess.STDOUT, timeout=30)

paths = []
for label in ('baseline', 'cached', 'allocation-diagnostic', 'prime-import-fixed'):
    paths += [row['path'] for row in json.loads((perf / f'camera-blob-transfer-{label}.json').read_text())['photos']]
paths.append(json.loads((perf / 'camera-blob-actual-stream-photo.json').read_text())['path'])
paths += ['/sdcard/Pictures/IMG_20261019_' + stamp + '.jpg'
          for stamp in ('034341', '034346', '034351', '034643', '034647', '034929')]
video = json.loads((perf / 'camera-prime-import-video-zoom-snapshot.json').read_text())
paths += [video['movie'], video['photo']]
assert len(paths) == len(set(paths)) == 21
records = []
for path in paths:
    assert re.fullmatch(r'/sdcard/(Pictures/IMG_20261019_\d{6}\.jpg|Movies/VID_20261019_\d{6}\.mp4)', path)
    target = perf / ('blob-probe-archive-' + Path(path).name)
    subprocess.run(args + ['pull', path, str(target)], check=True, timeout=30, stdout=subprocess.DEVNULL)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    assert shell('sha256sum ' + shlex.quote(path)).split()[0] == digest
    canonical = path.replace('/sdcard/', '/storage/emulated/0/')
    uri = 'content://media/external/' + ('video' if path.endswith('.mp4') else 'images') + '/media'
    selection = "_data='" + canonical + "'"
    rows = shell('content query --uri ' + uri + ' --projection _id:_data --where ' + shlex.quote(selection))
    found = re.findall(r'Row: \d+ _id=(\d+), _data=(.+)', rows)
    assert len(found) == 1 and found[0][1].strip() == canonical, rows
    records.append({'device_path': path, 'canonical': canonical, 'archive': str(target),
                    'sha256': digest, 'uri': uri, 'id': int(found[0][0]), 'bytes': target.stat().st_size})

(perf / 'camera-blob-probes-media-archive.json').write_text(json.dumps(records, indent=2) + '\n')
for record in records:
    assert shell('sha256sum ' + shlex.quote(record['device_path'])).split()[0] == record['sha256']
    selection = "_id=" + str(record['id']) + " AND _data='" + record['canonical'] + "'"
    command = ' --uri ' + record['uri'] + ' --where ' + shlex.quote(selection)
    output = shell('content delete' + command)
    assert 'Error' not in output and 'Exception' not in output, output
    assert 'Row:' not in shell('content query' + command)
    assert shell('test ! -e ' + shlex.quote(record['device_path']) + ' && echo absent').strip() == 'absent'
    record['deleted'] = True
    (perf / 'camera-blob-probes-media-cleanup.json').write_text(json.dumps(records, indent=2) + '\n')
print('Archived and verified deletion of', len(records), 'own probe files;', sum(r['bytes'] for r in records), 'bytes')
print(shell('df -h /data'))
