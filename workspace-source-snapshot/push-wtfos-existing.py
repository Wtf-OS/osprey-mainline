from pathlib import Path
import subprocess, os
root=Path('/home/debian/osprey-port/lineage')
helper='!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
env=dict(os.environ, GCM_INTERACTIVE='never', GIT_TERMINAL_PROMPT='0')
for repo in ['device/motorola/osprey','frameworks/base']:
    print(repo,flush=True)
    subprocess.run(['git','-c','credential.helper=','-c','credential.helper='+helper,
                    'push','wtfos','HEAD:refs/heads/lineage-22.1-wtfos'],cwd=root/repo,env=env,check=True)
