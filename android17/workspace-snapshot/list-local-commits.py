import subprocess,json
from pathlib import Path
rows=json.loads(Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/git-inventory.json').read_text())
for x in rows:
 if 'lineage-24.0-mainline'!=x['branch']:continue
 p=x['path']
 r=subprocess.run(['git','-C',p,'log','--oneline','refs/remotes/m/lineage-24.0..HEAD'],text=True,capture_output=True)
 print(p.removeprefix('/home/debian/osprey-port/lineage/'),r.stdout.strip() or '(no local commits)')