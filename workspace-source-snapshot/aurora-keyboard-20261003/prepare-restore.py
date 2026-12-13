from pathlib import Path
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey'); a=w/'aurora-keyboard-20261003'
rels=[line.split()[1].split('/files/',1)[1] for line in (a/'expected-files.txt').read_text().splitlines()]
b='/data/local/tmp/osprey-ime-backup-20261003'
s=['#!/system/bin/sh','set -eu',f'echo "f3504fa0dca33b6115ab925576c3fbaa5af385bf71dc799160fe3707f637a017  {b}/framework.jar" | sha256sum -c -','mount -o remount,rw /',"trap 'mount -o remount,ro / || true' EXIT"]
for rel in rels:
    t='/system/framework/'+rel
    s += [f'cp {b}/{rel} {t}.restore',f'chown 0:0 {t}.restore',f'chmod 644 {t}.restore',f'chcon u:object_r:system_file:s0 {t}.restore',f'mv {t}.restore {t}']
s+=['sync','sha256sum /system/framework/framework.jar']
(a/'restore.sh').write_text('\n'.join(s)+'\n')
