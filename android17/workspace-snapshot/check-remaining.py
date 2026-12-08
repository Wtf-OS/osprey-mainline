import json,subprocess,concurrent.futures
from pathlib import Path
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
rows=json.loads((w/'android17-port/git-inventory.json').read_text())
def inspect(x):
 p=x['path'];r=subprocess.run(['git','-c','core.fileMode=false','-c','core.autocrlf=false','-C',p,'diff','--numstat','--ignore-cr-at-eol'],capture_output=True,text=True)
 assert r.returncode==0,p
 if r.stdout.strip():return {'path':p,'changes':r.stdout.strip()}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: changes=[x for x in ex.map(inspect,rows) if x]
(w/'android17-port/remaining-content-changes.json').write_text(json.dumps(changes,indent=2)+'\n')
for x in changes:print(x['path'],x['changes'][:700])
print('Remaining tracked content diffs:',len(changes),flush=True)