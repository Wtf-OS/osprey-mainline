from pathlib import Path
import subprocess

root = Path('/home/debian/osprey-port/lineage')
for component, module in [('external/google-highway', 'libhwy'), ('external/skia', 'libskia_skcms')]:
    repo = root / component
    path = repo / 'Android.bp'
    text = path.read_text()
    before = f'    name: "{module}",\n    host_supported: true,'
    after = f'    name: "{module}",\n    host_supported: true,\n    vendor_available: true,'
    assert text.count(before) == 1
    subprocess.run(['git', '-C', str(repo), 'switch', '-c', 'lineage-23.2-mainline'], check=True)
    path.write_text(text.replace(before, after))
    subprocess.run(['git', '-C', str(repo), 'add', 'Android.bp'], check=True)
    subprocess.run(['git', '-C', str(repo), 'commit', '-m', f'fix(build): expose {module} for vendor JPEG XL dependencies'], check=True)
