from pathlib import Path
import subprocess

root = Path('/home/debian/osprey-port/lineage')
repo = root / 'device/motorola/msm8916-common'
path = repo / 'mainline.mk'
source = path.read_text()
assert source.count('\n+    ') == 3
path.write_text(source.replace('\n+    ', '\n    '))
subprocess.run(['git', '-C', str(repo), 'add', 'mainline.mk'], check=True)
subprocess.run(['git', '-C', str(repo), 'commit', '-m', 'build: remove stray patch markers from mainline product'], check=True)
