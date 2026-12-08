from pathlib import Path
import shutil, subprocess, json, hashlib

port = Path('/home/debian/osprey-port')
r = port / 'lineage'
common = r / 'device/motorola/msm8916-common'
kernel = port / 'linux-mainline-osprey'
w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
dts = kernel / 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dts'
s = dts.read_text()
if '&venus { status = "okay"; };' not in s:
    s += '\n&venus { status = "okay"; };\n'
    dts.write_text(s)
fwdir = common / 'mainline-boot/firmware/qcom/venus-1.8'
fwdir.mkdir(parents=True, exist_ok=True)
donor = r / 'vendor/motorola/msm8916-common/proprietary/vendor/firmware/venus.mbn'
assert donor.read_bytes()[:4] == b'\x7fELF'
shutil.copy2(donor, fwdir / 'venus.mbn')
modules = ['videobuf2-dma-contig', 'v4l2-mem2mem', 'venus-core', 'venus-enc']
for name in modules:
    candidates = list((port / 'mainline-a16-out').rglob(name + '.ko'))
    assert len(candidates) == 1, (name, candidates)
    shutil.copy2(candidates[0], common / 'mainline-boot/modules' / (name + '.ko'))
hardware = common / 'mainline-boot/osprey-hardware.sh'
s = hardware.read_text()
if '# Hardware AVC encoder; camera/USB remain usable if probing fails.' not in s:
    s += '\n# Hardware AVC encoder; camera/USB remain usable if probing fails.\n'
    s += 'for name in videobuf2-dma-contig v4l2-mem2mem venus-core venus-enc; do\n'
    s += '    if ! load "$name"; then echo "Venus module $name failed" >&2; break; fi\ndone\n'
    hardware.write_text(s)
xml = common / 'mainline-camera/media_codecs_c2.xml'
xml.write_text('''<?xml version="1.0" encoding="utf-8"?>
<MediaCodecs>
    <Encoders>
        <MediaCodec name="c2.v4l2.avc.encoder" type="video/avc">
            <Limit name="size" min="96x96" max="1920x1088" />
            <Limit name="alignment" value="2x2" />
            <Limit name="block-size" value="16x16" />
            <Limit name="blocks-per-second" range="1-244800" />
            <Limit name="bitrate" range="64000-20000000" />
            <Limit name="concurrent-instances" max="1" />
        </MediaCodec>
    </Encoders>
</MediaCodecs>
''')
mk = common / 'mainline.mk'
s = mk.read_text()
if 'PRODUCT_SOONG_NAMESPACES += external/v4l2_codec2' not in s:
    s += '''
# Mainline Venus AVC encoding; keep software codecs as a fallback.
PRODUCT_SOONG_NAMESPACES += external/v4l2_codec2
PRODUCT_PACKAGES += android.hardware.media.c2-service-v4l2 libc2plugin_store
PRODUCT_VENDOR_PROPERTIES += ro.vendor.v4l2_codec2.encode_concurrent_instances=1
PRODUCT_COPY_FILES += \\
    device/motorola/msm8916-common/mainline-camera/media_codecs_c2.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_codecs_c2.xml \\
    device/motorola/msm8916-common/mainline-boot/firmware/qcom/venus-1.8/venus.mbn:$(TARGET_COPY_OUT_VENDOR)/firmware/qcom/venus-1.8/venus.mbn
'''
    mk.write_text(s)
rc = r / 'external/v4l2_codec2/service/android.hardware.media.c2-service-v4l2.rc'
s = rc.read_text()
assert 'group mediadrm drmrpc' in s
if 'group mediadrm drmrpc camera' not in s:
    rc.write_text(s.replace('group mediadrm drmrpc', 'group mediadrm drmrpc camera'))
print('Venus firmware, modules, DTB source and Codec2 product inputs prepared.')
