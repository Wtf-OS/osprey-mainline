import subprocess,os
helper='!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
git=['git','-c','credential.helper=','-c','credential.helper='+helper]
env=dict(os.environ,GCM_INTERACTIVE='never',GIT_TERMINAL_PROMPT='0')
p='/home/debian/osprey-port/lineage/device/motorola/osprey'
subprocess.run(git+['-C',p,'push','wtfos','HEAD:refs/heads/lineage-24.0-mainline'],env=env,check=True)