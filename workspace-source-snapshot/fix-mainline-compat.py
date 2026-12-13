from pathlib import Path
import subprocess
base = Path('/home/debian/osprey-port/lineage')
for path, revision, subject, reason in [
    ('system/core','117788d12ca3a57d17f01d843e39086e8aea8ff3','fix(mainline): restore runtime error handling','Revert inherited legacy processgroup and RefBase bypasses.\nMainline requires real cgroup setup errors and fatal stack-pointer\nvalidation. Restore the upstream cgroup configuration.'),
    ('system/netd','4316fe78767b0c05268f0b5378f1d6fb7546276d','fix(mainline): require BPF and bandwidth setup','Revert inherited legacy netd fallbacks. Require cgroup v2 and\nsuccessful BPF and bandwidth initialization, and restore zygote\nrestart dependencies. Do not silently disable accounting.'),
]:
    repo = base/path
    def git(*args): return subprocess.check_output(['git','-C',str(repo),*args],text=True)
    assert git('branch','--show-current').strip() == 'lineage-22.1-mainline'
    assert not git('diff','--name-only').strip() and not git('diff','--cached','--name-only').strip()
    git('revert','--no-commit',revision)
    print(git('commit','-m',subject,'-m',reason),flush=True)
