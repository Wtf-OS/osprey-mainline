from pathlib import Path

p = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/Android.bp')
s = p.read_text()
assert 'use_embedded_native_libs: true,' in s
assert 'sdk_version:' in s
assert '"libjni_jpegutil"' in s and '"libjni_tinyplanet"' in s
if 'jni_uses_platform_apis:' not in s:
    s = s.replace('    use_embedded_native_libs: true,',
                  '    use_embedded_native_libs: true,\n    jni_uses_platform_apis: true,', 1)
    p.write_text(s)
assert 'jni_uses_platform_apis: true,' in p.read_text()
print('Camera2 uses its existing platform JNI variants; rerun the scoped Codec2 build.')
