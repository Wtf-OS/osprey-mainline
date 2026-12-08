from pathlib import Path

tree = Path('/home/debian/osprey-port/lineage/external/v4l2_codec2')
p = tree / 'v4l2/V4L2Device.cpp'
s = p.read_text()
old = '        ALOGEQ("VIDIOC_QBUF failed");'
new = '''        ALOGEQ("VIDIOC_QBUF failed: errno=%d (%s), index=%u, planes=%u, "
               "length=%u, used=%u, offset=%u, fd=%d", errno, strerror(errno),
               v4l2Buffer->index, v4l2Buffer->length,
               v4l2Buffer->m.planes[0].length, v4l2Buffer->m.planes[0].bytesused,
               v4l2Buffer->m.planes[0].data_offset, v4l2Buffer->m.planes[0].m.fd);'''
if old in s:
    assert s.count(old) == 1
    p.write_text(s.replace(old, new))
assert new in p.read_text()
p = tree / 'v4l2/V4L2Encoder.cpp'
s = p.read_text()
old = '        ALOGE("Failed to queue input buffer using QueueDMABuf");'
new = '''        ALOGE("Failed to queue input buffer using QueueDMABuf: coded=%dx%d, "
              "allocation=%zu, sourceStride=%u, sourceSize=%zu",
              mInputLayout->mCodedSize.width, mInputLayout->mCodedSize.height,
              mInputLayout->mPlanes[0].mSize, planes[0].mStride, planes[0].mSize);'''
if '"allocation=%u, sourceStride=%d, sourceSize=%zu"' in s:
    s = s.replace('"allocation=%u, sourceStride=%d, sourceSize=%zu"',
                  '"allocation=%zu, sourceStride=%u, sourceSize=%zu"')
    p.write_text(s)
if old in s:
    assert s.count(old) == 1
    p.write_text(s.replace(old, new))
assert new in p.read_text()
