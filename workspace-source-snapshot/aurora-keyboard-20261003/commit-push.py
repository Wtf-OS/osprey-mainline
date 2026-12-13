from pathlib import Path
import os, subprocess
b=Path('/home/debian/osprey-port/lineage/frameworks/base')
subprocess.run(['git','diff','--check'],cwd=b,check=True)
subprocess.run(['git','add','--','services/core/java/com/android/server/inputmethod/ZeroJankProxy.java'],cwd=b,check=True)
subprocess.run(['git','commit','-m','fix(ime): support synchronous input clients in proxy','-m','The installed boot framework disables ZeroJankProxy while services enables it. Returning null to synchronous clients prevents IME binding. Queue the synchronous call behind addClient using the existing identity-preserving offload executor, share session setup with the async path and propagate original caller-check exceptions.'],cwd=b,check=True)
env=dict(os.environ,GCM_INTERACTIVE='never',GIT_TERMINAL_PROMPT='0')
helper='!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
subprocess.run(['git','-c','credential.helper=','-c','credential.helper='+helper,'push','https://github.com/Wtf-OS/android_frameworks_base.git','HEAD:refs/heads/lineage-22.1-wtfos'],cwd=b,env=env,check=True)
print(subprocess.check_output(['git','status','--short','--branch'],cwd=b,text=True))
