"""Rebuild the Osprey Codec2 component using the saved Soong recipes."""
from pathlib import Path
import sys

port = Path.home() / 'osprey-port'
root = port / 'lineage'
interface = root / 'external/v4l2_codec2/components/EncodeInterface.cpp'
old = '0u, static_cast<uint64_t>(BufferUsage::VIDEO_ENCODER)))'
new = ('0u, static_cast<uint64_t>(BufferUsage::VIDEO_ENCODER) |\n'
       '                                             C2MemoryUsage::CPU_READ))')
text = interface.read_text()
text = text.replace(new + ')', new)
assert text.count(old) + text.count(new) == 1
updated = text.replace(old, new)
if updated != interface.read_text():
    interface.write_text(updated)

helper = Path(__file__).resolve().parents[2] / 'performance/build-bluetooth-scoped.py'
recipe = helper.read_text().replace("'bluetooth-scoped'", "'scrcpy-codec2-scoped'")
recipe = recipe.replace("{'Bluetooth', 'BluetoothLib', 'com.android.bt'}",
                        "{'libv4l2_codec2_components'}")
recipe = recipe.replace("'# Module:  BluetoothLib\\n'", "'# Module:  libv4l2_codec2_components\\n'")
recipe = recipe.replace(
    'packages/modules/Bluetooth/apex/com.android.bt/android_common_com.android.bt/com.android.bt.capex',
    'external/v4l2_codec2/components/libv4l2_codec2_components/'
    'android_vendor_arm_armv8-a_cortex-a53_shared/libv4l2_codec2_components.so')
assert 'libv4l2_codec2_components.so' in recipe
if sys.argv[1:] == ['layout']:
    encoder = root / 'external/v4l2_codec2/v4l2/V4L2Encoder.cpp'
    old_layout = '''    // Calculate the input coded size from the format.
    // TODO(dstaessens): How is this different from mInputLayout->coded_size()?
    mInputCodedSize = V4L2Device::allocatedSizeFromV4L2Format(*format);'''
    new_layout = '''    // Venus includes trailing allocation padding in NV12 sizeimage.
    // The negotiated dimensions determine the chroma offset.
    mInputCodedSize = format->fmt.pix_mp.pixelformat == V4L2_PIX_FMT_NV12
                              ? mInputLayout->mCodedSize
                              : V4L2Device::allocatedSizeFromV4L2Format(*format);'''
    source = encoder.read_text()
    assert source.count(old_layout) + source.count(new_layout) == 1
    if old_layout in source:
        encoder.write_text(source.replace(old_layout, new_layout))
    recipe = recipe.replace('scrcpy-codec2-scoped', 'scrcpy-layout-scoped')
    recipe = recipe.replace('libv4l2_codec2_components', 'libv4l2_codec2_v4l2')
    recipe = recipe.replace('external/v4l2_codec2/components/', 'external/v4l2_codec2/v4l2/')
recipe = recipe.replace('graph.write_text(text+', '''# The scoped build uses generated headers from the full build.
for alias in sorted(set(re.findall(r'dedup-[0-9a-f]+', text))):
    aliases.append('build '+alias+': phony')
graph.write_text(text+''')
exec(compile(recipe, str(helper), 'exec'), {})
