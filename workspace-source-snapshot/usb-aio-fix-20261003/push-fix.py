import os
import subprocess
k = '/home/debian/osprey-port/lineage/kernel/motorola/msm8916'
env = dict(os.environ, GCM_INTERACTIVE='never', GIT_TERMINAL_PROMPT='0')
helper = '!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
subprocess.run(['git', '-c', 'credential.helper=', '-c', 'credential.helper=' + helper, 'push', 'wtfos', 'HEAD:refs/heads/experimental/osprey-usb-f2fs'], cwd=k, env=env, check=True)
