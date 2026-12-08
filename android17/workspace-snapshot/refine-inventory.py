from pathlib import Path
import json,subprocess,concurrent.futures
p=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/git-inventory.json')
rows=json.loads(p.read_text())
def inspect(x):
 root=x['path']
 def git(*args): return subprocess.check_output(['git','-c','core.fileMode=false','-c','core.autocrlf=false','-C',root,*args],text=True).strip()
 x['status']=git('status','--porcelain','-uno')
 x['stat']=git('diff','--stat')
 if x['status'] and len(x['status'].splitlines())<80:
  x['diff']=git('diff','--ignore-cr-at-eol')
 return x
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: rows=list(ex.map(inspect,rows))
p.write_text(json.dumps(rows,indent=2)+'\n')
for x in rows:
 if 'mainline' in x['branch'] or 'Wtf-OS' in x['remotes'] or (x['status'] and x.get('diff')):
  print(x['path'].removeprefix('/home/debian/osprey-port/lineage/'),x['branch'],'tracked='+str(len(x['status'].splitlines())),'new='+str(len(x['untracked'].splitlines())))