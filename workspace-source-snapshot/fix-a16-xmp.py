from pathlib import Path
import subprocess

repo = Path('/home/debian/osprey-port/lineage/external/XMP-Toolkit-SDK')
def git(*args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()
assert not git('status', '--porcelain'), 'Preserve existing changes'
git('switch', '-c', 'lineage-23.2-mainline')
path = repo / 'Android.bp'
source = path.read_text()
for name in ('zuid_md5', 'xmp_toolkit_sdk'):
    needle = f'name: "{name}",\n    host_supported: true,'
    assert source.count(needle) == 1
    source = source.replace(needle, needle + '\n    vendor_available: true,')
path.write_text(source)
git('add', 'Android.bp')
print(git('commit', '-m', 'build: enable vendor variants for XMP dependencies'))
