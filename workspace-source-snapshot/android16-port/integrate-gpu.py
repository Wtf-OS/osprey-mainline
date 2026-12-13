from pathlib import Path
import hashlib, json, re, shutil, subprocess

repo = Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common')
stage = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/mainline-probe/mesa-libs')
dest = repo / 'gpu'
dest.mkdir(exist_ok=True)
assert not (dest / 'Android.bp').exists()
names = ['libglapi', 'libgallium_dri', 'libEGL_adreno', 'libGLESv1_CM_adreno', 'libGLESv2_adreno']
blocks = []
receipts = []
for name in names:
    path = stage / (name + '.so')
    data = path.read_bytes()
    assert data[:5] == b'\x7fELF\x01', name
    dynamic = subprocess.check_output(['readelf', '-d', str(path)], text=True)
    needed = re.findall(r'Shared library: \[([^]]+)\]', dynamic)
    deps = [x[:-3] for x in needed if x not in ('libc.so', 'libm.so', 'libdl.so')]
    shutil.copyfile(path, dest / path.name)
    blocks.append('cc_prebuilt_library_shared {\n' +
                  f'    name: "{name}",\n    vendor: true,\n    compile_multilib: "32",\n' +
                  f'    srcs: ["{path.name}"],\n' +
                  ('    relative_install_path: "egl",\n' if '_adreno' in name else '') +
                  '    shared_libs: ' + json.dumps(deps) + ',\n' +
                  '    strip: { none: true },\n}\n')
    receipts.append(dict(name=name, sha256=hashlib.sha256(data).hexdigest(), needed=needed))
(dest / 'Android.bp').write_text('// NDK API 35 Freedreno inputs; ELF dependency checks remain enabled.\n' + '\n'.join(blocks))
(dest / '.gitignore').write_text('*.so\n')
(dest / 'inputs.json').write_text(json.dumps(receipts, indent=2) + '\n')
product = repo / 'mainline.mk'
product.write_text(product.read_text() + '\nPRODUCT_PACKAGES += ' + ' '.join(names) + '\nPRODUCT_VENDOR_PROPERTIES += ro.hardware.egl=adreno\n')
subprocess.run(['git', '-C', str(repo), 'add', 'gpu/Android.bp', 'gpu/.gitignore', 'gpu/inputs.json', 'mainline.mk'], check=True)
subprocess.run(['git', '-C', str(repo), 'commit', '-m', 'feat(mainline): package Freedreno GLES for Android 16'], check=True)
