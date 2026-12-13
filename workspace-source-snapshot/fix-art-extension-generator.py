from pathlib import Path
import struct
workspace=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
script=workspace/'build-phone-art.py'
text=script.read_text(encoding='utf-8-sig')
text=text.replace("    selected = range(boundary) if index == 0 else range(boundary, len(locations))", "    # dex2oat appends the first extension JAR name to this base filename.\n    output_name = 'boot'\n    selected = range(boundary) if index == 0 else range(boundary, len(locations))")
text=text.replace('arm / (name + ".art")', 'arm / (output_name + ".art")')
text=text.replace('arm / (name + ".oat")', 'arm / (output_name + ".oat")')
text=text.replace("f'--oat-location=/system/framework/{name}.oat'", "'--oat-location=/system/framework/boot.oat'")
text=text.replace("for vdex in list(arm.glob('*.vdex')):\n    destination", "for vdex in list(arm.glob('*.vdex')):\n    if vdex.is_symlink():\n        continue\n    destination")
text += '''\ndef component_count(path):
    header = path.read_bytes()[:16]
    assert header[:4] == b'art\\n', path
    return struct.unpack_from('<I', header, 12)[0]
assert component_count(arm / 'boot.art') == boundary
assert component_count(arm / 'boot-framework-adservices.art') == len(locations) - boundary
assert (arm / 'boot-framework-adservices.oat').is_file()
assert (output / 'framework/boot-framework-adservices.vdex').is_file()
print('Validated primary and extension component counts and runtime filenames', flush=True)
'''
script.write_text(text)
arm=workspace/'launch-measurements/phone-matched-art/framework/arm'
for path in [arm/'boot.art',arm/'boot-framework-adservices-framework-adservices.art']:
    print(path.name,struct.unpack_from('<I',path.read_bytes(),12)[0])
