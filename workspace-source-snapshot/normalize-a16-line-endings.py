from pathlib import Path
import concurrent.futures
import subprocess
import sys

root = Path('/home/debian/osprey-port/lineage')
paths = sys.argv[1:] or subprocess.check_output(['repo', 'list', '-p'], cwd=root).decode().splitlines()

def normalize(path):
    cwd = root / path
    git = ['git', '-c', 'core.fileMode=false', '-C', str(cwd)]
    clean = subprocess.run([*git, '-c', 'core.autocrlf=true', 'diff', '--no-ext-diff', '--no-textconv', '--quiet']).returncode == 0
    clean = clean and subprocess.run([*git, 'diff', '--cached', '--quiet']).returncode == 0
    if not clean:
        raise RuntimeError('Refusing to normalize modified source: ' + path)
    subprocess.run([*git, 'config', 'core.autocrlf', 'false'], check=True)
    entries = subprocess.check_output([*git, 'ls-files', '--eol', '-z']).split(b'\0')
    count = 0
    normalized = []
    for entry in entries:
        if not entry:
            continue
        meta, filename = entry.split(b'\t', 1)
        flags = meta.split()
        if flags[0] == b'i/lf' and flags[1] in (b'w/crlf', b'w/mixed') and b'eol=crlf' not in meta:
            file = cwd / filename.decode()
            assert not file.is_symlink()
            data = file.read_bytes()
            file.write_bytes(data.replace(b'\r\n', b'\n'))
            count += 1
            normalized.append(filename.decode())
    for offset in range(0, len(normalized), 500):
        subprocess.run([*git, 'update-index', '--', *normalized[offset:offset + 500]], check=True)
    subprocess.run([*git, 'diff', '--cached', '--quiet'], check=True)
    return path, count

with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    for path, count in pool.map(normalize, paths):
        if count:
            print(path, ': normalized', count, 'tracked text files', flush=True)
