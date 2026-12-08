from pathlib import Path
import subprocess,json,concurrent.futures
base=Path('/home/debian/osprey-port/lineage')
paths=subprocess.check_output(['.repo/repo/repo','list','-p'],cwd=base,text=True).splitlines()
extra=[Path('/home/debian/osprey-port/linux-mainline-osprey'),Path('/home/debian/osprey-port/libcamera-osprey'),Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/manifest-docs')]
def inspect(p):
 def git(*a):
  r=subprocess.run(['git','-C',str(p),*a],text=True,capture_output=True)
  return r.stdout.strip()
 remote=git('remote','-v');branch=git('branch','--show-current');status=git('status','--porcelain','-uno')
 if status or 'Wtf-OS' in remote or 'mainline' in branch:
  return {'path':str(p),'branch':branch,'head':git('rev-parse','HEAD'),'remotes':remote,'status':status,'untracked':git('ls-files','--others','--exclude-standard'),'log':git('log','-4','--oneline')}
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 data=[x for x in ex.map(inspect,[base/p for p in paths]+extra) if x]
Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/git-inventory.json').write_text(json.dumps(data,indent=2)+'\n')
for x in data:
 print(x['path'],x['branch'],'dirty='+str(bool(x['status'])),'untracked='+str(len(x['untracked'].splitlines())))