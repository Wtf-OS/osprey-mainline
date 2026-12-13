from pathlib import Path
import hashlib
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/aurora-keyboard-20261003')
b=w/'backup'
(w/'expected-restored-framework-art.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  /system/framework/'+str(p.relative_to(b))+'\n' for p in sorted(b.rglob('*')) if p.is_file()))
