import concurrent.futures
import json
import pathlib
import subprocess

ROOT = pathlib.Path('/home/debian/osprey-port/lineage')
STAGE = pathlib.Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port')

def run(path, *args):
    return subprocess.check_output(['git', '-C', str(path), *args])

def normalize(relative):
    path = ROOT / relative
    dirty = set(run(path, 'diff', '--name-only', 'HEAD', '-z').split(b'\0'))
    subprocess.run(['git', '-C', str(path), 'config', 'core.autocrlf', 'false'], check=True)
    changed = 0
    skipped = []
    for record in run(path, 'ls-files', '--eol', '-z').split(b'\0'):
        if not record:
            continue
        metadata, filename = record.split(b'\t', 1)
        fields = metadata.split()
        if fields[:2] != [b'i/lf', b'w/crlf']:
            continue
        if filename in dirty:
            skipped.append(filename.decode())
            continue
        target = path / filename.decode()
        if target.is_symlink():
            continue
        data = target.read_bytes()
        assert b'\0' not in data, str(target)
        target.write_bytes(data.replace(b'\r\n', b'\n'))
        changed += 1
    return dict(path=relative, normalized=changed, skipped_dirty=skipped)

paths = (ROOT / '.repo/project.list').read_text().splitlines()
results = []
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    for row in pool.map(normalize, paths):
        results.append(row)
        if row['normalized'] or row['skipped_dirty']:
            print(row, flush=True)
(STAGE / 'normalization-results.json').write_text(json.dumps(results, indent=2) + '\n')
print('Normalized tracked LF text files:', sum(row['normalized'] for row in results), flush=True)
print('Skipped actual local edits:', sum(len(row['skipped_dirty']) for row in results), flush=True)
