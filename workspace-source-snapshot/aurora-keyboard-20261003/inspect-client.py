from pathlib import Path
import subprocess, zipfile, re
r=Path('/home/debian/osprey-port/lineage')
p=r/'out/target/product/osprey/system/framework/framework.jar'
with zipfile.ZipFile(p) as z:
    for name in z.namelist():
        if not re.fullmatch(r'classes\d*\.dex',name): continue
        dex=z.read(name)
        if b'InputMethodManager;' not in dex: continue
        f=Path('/tmp/osprey-framework-client-'+name); f.write_bytes(dex)
        dump=subprocess.check_output([str(r/'out/host/linux-x86/bin/dexdump'),'-d',str(f)],text=True,errors='replace')
        for block in re.split(r'(?=Class #\d+)',dump):
            if "'Landroid/view/inputmethod/InputMethodManager;'" not in block[:500]: continue
            lines=block.splitlines()
            for i,l in enumerate(lines):
                if '.startInputOrWindowGainedFocus' in l:
                    print('\n'.join(lines[max(0,i-4):i+5]))
