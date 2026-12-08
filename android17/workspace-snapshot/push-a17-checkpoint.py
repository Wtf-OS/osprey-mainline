from pathlib import Path
import subprocess,os,json,concurrent.futures
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
helper='!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
git=['git','-c','credential.helper=','-c','credential.helper='+helper]
env=dict(os.environ,GCM_INTERACTIVE='never',GIT_TERMINAL_PROMPT='0')
for path,repo in [('mainline-source','osprey-mainline'),('manifest-docs','android_manifest_wtfos')]:
 p=w/path;url='https://github.com/Wtf-OS/'+repo+'.git'
 subprocess.run(git+['-C',str(p),'push',url,'HEAD:refs/heads/lineage-24.0-mainline'],check=True,env=env)
 head=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()
 remote=subprocess.check_output(git+['-C',str(p),'ls-remote',url,'refs/heads/lineage-24.0-mainline'],env=env,text=True).split()[0]
 assert head==remote,repo
 print(repo,head,'verified',flush=True)