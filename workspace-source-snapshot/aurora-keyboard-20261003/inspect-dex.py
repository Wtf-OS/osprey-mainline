from pathlib import Path
import subprocess, zipfile, re
r=Path('/home/debian/osprey-port/lineage')
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/aurora-keyboard-20261003')
for jar in ['framework.jar']:
    z=zipfile.ZipFile(r/'out/target/product/osprey/system/framework'/jar)
    for name in z.namelist():
        if not re.fullmatch(r'classes\d*\.dex',name): continue
        p=Path('/tmp')/('osprey-ime-'+jar+'-'+name)
        p.write_bytes(z.read(name))
        dump=subprocess.check_output([str(r/'out/host/linux-x86/bin/dexdump'),'-d',str(p)],text=True,errors='replace')
        for block in re.split(r'(?=Class #\d+)',dump):
            head=block[:400]
            if ('inputmethod/FeatureFlagsImpl;' in head or 'inputmethod/Flags;' in head):
                lines=block.splitlines()
                for i,l in enumerate(lines):
                    if "'useZeroJankProxy'" in l:
                        print(jar,head[:180], '\n'.join(lines[max(0,i-3):i+38]))
            if 'InputMethodManagerService$Lifecycle;' in head:
                lines=block.splitlines()
                for i,l in enumerate(lines):
                    if "'onStart'" in l:
                        print(jar, '\n'.join(lines[i:i+70]))


