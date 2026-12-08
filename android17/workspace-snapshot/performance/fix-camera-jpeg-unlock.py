from pathlib import Path
import difflib

base = Path('/home/debian/osprey-port/lineage')
perf = Path(__file__).resolve().parent
root = base/'frameworks/av/services/camera/libcameraservice/device3'
patch = ''
p = root/'Camera3StreamInterface.h'
before = p.read_text()
needle = '            status_t res =  _buffer->lockAsync(usage, dstBuffer, fenceFd);'
assert before.count(needle)==1
after = before.replace(needle,'            res = _buffer->lockAsync(usage, dstBuffer, fenceFd);')
(perf/'Camera3StreamInterface-before-unlock.h').write_text(before)
p.write_text(after)
patch += ''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/services/camera/libcameraservice/device3/'+p.name,tofile='b/services/camera/libcameraservice/device3/'+p.name))
p = root/'Camera3OutputStream.cpp'
before = p.read_text()
a = before.index('status_t Camera3OutputStream::fixUpHidlJpegBlobHeader(')
b = before.index('\nbool Camera3OutputStream::processRemovedConsumerLocked(',a)
body = before[a:b]
assert body.count('    graphicBuffer->unlock();')==1
body = body.replace('    graphicBuffer->unlock();\n','')
needle = '    uint8_t *hidlHeaderStart ='
assert body.count(needle)==1
body = body.replace(needle,'''    const uint32_t bufferSize = graphicBuffer->getWidth();
    if (bufferSize < sizeof(camera_jpeg_blob_t) || bufferSize < sizeof(CameraBlob)) {
        ALOGE("%s: JPEG buffer too small for blob headers: %" PRIu32,
                __FUNCTION__, bufferSize);
        return BAD_VALUE;
    }

''' + needle)
for start,end in [
    ('    // Check that the jpeg buffer is big enough to contain HIDL camera blob\n', '    camera_jpeg_blob_t *hidlBlobHeader'),
    ('    // Check that the jpeg buffer is big enough to contain AIDL camera blob\n', '    if (static_cast<uint8_t*>(mapped) + blobSizeBytes > aidlHeaderStart)')]:
    x=body.index(start);y=body.index(end,x);body=body[:x]+body[y:]
body = body.replace('graphicBuffer->getWidth() - sizeof', 'bufferSize - sizeof')
body = body.replace('    camera_jpeg_blob_t *hidlBlobHeader = reinterpret_cast<camera_jpeg_blob_t *>(hidlHeaderStart);',
                    '    camera_jpeg_blob_t hidlBlobHeader;\n    memcpy(&hidlBlobHeader, hidlHeaderStart, sizeof(hidlBlobHeader));')
body = body.replace('hidlBlobHeader->', 'hidlBlobHeader.')
body = body.replace('static_cast<uint8_t*>(mapped) + blobSizeBytes > aidlHeaderStart',
                    'blobSizeBytes > bufferSize - sizeof(CameraBlob)')
after = before[:a]+body+before[b:]
(perf/'Camera3OutputStream-before-unlock.cpp').write_text(before)
p.write_text(after)
patch += ''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/services/camera/libcameraservice/device3/'+p.name,tofile='b/services/camera/libcameraservice/device3/'+p.name))
(perf/'camera-jpeg-unlock.patch').write_text(patch)
