from pathlib import Path
import subprocess, re, shutil, json, hashlib

r = Path('/home/debian/osprey-port/lineage')
vendor = r / 'out/target/product/osprey/system/vendor'
w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
stage = w / 'venus-codec2-stage'
readelf = r / 'prebuilts/clang/host/linux-x86/clang-r596125/bin/llvm-readelf'
pending = [vendor / 'bin/hw/android.hardware.media.c2-service-v4l2', vendor / 'lib/libc2plugin_store.so']
seen = set()
records = []
while pending:
    p = pending.pop()
    if p in seen: continue
    seen.add(p)
    assert p.is_file(), p
    needed = re.findall(r'Shared library: \[(.*?)\]', subprocess.check_output([str(readelf), '-d', str(p)], text=True))
    for name in needed:
        candidate = vendor / 'lib' / name
        if candidate.is_file(): pending.append(candidate)
    rel = p.relative_to(vendor)
    dest = stage / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, dest)
    records.append({'path': str(rel), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'needed': needed})
for rel in ['etc/init/android.hardware.media.c2-service-v4l2.rc',
            'etc/vintf/manifest/android.hardware.media.c2-service-v4l2.xml',
            'etc/seccomp_policy/android.hardware.media.c2-default-seccomp_policy']:
    p = vendor / rel
    assert p.is_file(), p
    dest = stage / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, dest)
p = r / 'device/motorola/msm8916-common/mainline-camera/media_codecs_c2.xml'
shutil.copy2(p, stage / 'etc/media_codecs_c2.xml')
(w / 'camera-codec2-dependencies.json').write_text(json.dumps(records, indent=2) + '\n')
print('Vendor ELF dependency closure:', len(records), 'files')
print('\n'.join(sorted(x['path'] for x in records)))
