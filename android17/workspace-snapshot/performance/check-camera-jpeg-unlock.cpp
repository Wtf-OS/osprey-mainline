#include <cassert>
#include <cstdint>
#include <cstring>
#include <cinttypes>
#include <memory>
#include <vector>
#include <unistd.h>
#include <cstdio>
using status_t=int;
constexpr int OK=0, BAD_VALUE=-22, GRALLOC_USAGE_SW_WRITE_OFTEN=3;
#define ALOGE(...) ((void)0)
template<class T>using sp=std::shared_ptr<T>;
namespace base {struct unique_fd {int fd;explicit unique_fd(int n):fd(n){}~unique_fd(){if(fd>=0)close(fd);}int release(){int n=fd;fd=-1;return n;}};}
struct ANativeWindowBuffer {};
struct GraphicBuffer:ANativeWindowBuffer {
 enum {USAGE_SW_READ_OFTEN=1,USAGE_SW_WRITE_RARELY=2};
 uint32_t width;std::vector<uint8_t>bytes;int lockResult=OK,locks=0,unlocks=0;bool locked=false;
 explicit GraphicBuffer(uint32_t w):width(w),bytes(w,0xA5){}
 static sp<GraphicBuffer>from(ANativeWindowBuffer *buffer){return buffer?sp<GraphicBuffer>(static_cast<GraphicBuffer*>(buffer),[](GraphicBuffer*){}):nullptr;}
 uint32_t getWidth(){return width;}
 int lockAsync(uint32_t,void **dst,int fence){if(fence>=0)close(fence);locks++;if(lockResult!=OK)return lockResult;locked=true;*dst=bytes.data();return OK;}
 int unlock(){unlocks++;if(!locked)return BAD_VALUE;locked=false;return OK;}
};
constexpr uint16_t CAMERA_JPEG_BLOB_ID=0xFF;
struct camera_jpeg_blob_t {uint16_t jpeg_blob_id;uint32_t jpeg_size;};
enum class CameraBlobId:int32_t {Jpeg=0xFF};
struct CameraBlob {CameraBlobId blobId;int32_t blobSizeBytes;};
struct Camera3OutputStream {status_t fixUpHidlJpegBlobHeader(ANativeWindowBuffer*,int);};
class GraphicBufferLocker {
public:
    GraphicBufferLocker(sp<GraphicBuffer> buffer) : _buffer(buffer) {}

    status_t lockAsync(uint32_t usage, void** dstBuffer, int fenceFd) {
        if (_buffer == nullptr) return BAD_VALUE;

        status_t res = OK;
        if (!_locked) {
            res = _buffer->lockAsync(usage, dstBuffer, fenceFd);
            if (res == OK) {
                _locked = true;
            }
        }
        return res;
    }

    status_t lockAsync(void** dstBuffer, int fenceFd) {
        return lockAsync(GRALLOC_USAGE_SW_WRITE_OFTEN, dstBuffer, fenceFd);
    }

    ~GraphicBufferLocker() {
        if (_locked && _buffer != nullptr) {
            auto res = _buffer->unlock();
            if (res != OK) {
                ALOGE("%s: Error trying to unlock buffer: %s (%d)", __FUNCTION__,
                        strerror(-res), res);
            }
        }
    }

private:
    sp<GraphicBuffer> _buffer;
    bool _locked = false;
};
status_t Camera3OutputStream::fixUpHidlJpegBlobHeader(ANativeWindowBuffer* anwBuffer, int fence) {
    // Lock the JPEG buffer for CPU read
    sp<GraphicBuffer> graphicBuffer = GraphicBuffer::from(anwBuffer);
    void* mapped = nullptr;
    base::unique_fd fenceFd(dup(fence));
    // Use USAGE_SW_WRITE_RARELY since we're going to re-write the CameraBlob
    // header.
    GraphicBufferLocker gbLocker(graphicBuffer);
    status_t res =
            gbLocker.lockAsync(
                    GraphicBuffer::USAGE_SW_READ_OFTEN | GraphicBuffer::USAGE_SW_WRITE_RARELY,
                    &mapped, fenceFd.release());
    if (res != OK) {
        ALOGE("%s: Failed to lock the buffer: %s (%d)", __FUNCTION__, strerror(-res), res);
        return res;
    }

    const uint32_t bufferSize = graphicBuffer->getWidth();
    if (bufferSize < sizeof(camera_jpeg_blob_t) || bufferSize < sizeof(CameraBlob)) {
        ALOGE("%s: JPEG buffer too small for blob headers: %" PRIu32,
                __FUNCTION__, bufferSize);
        return BAD_VALUE;
    }

    uint8_t *hidlHeaderStart =
            static_cast<uint8_t*>(mapped) + bufferSize - sizeof(camera_jpeg_blob_t);
    camera_jpeg_blob_t hidlBlobHeader;
    memcpy(&hidlBlobHeader, hidlHeaderStart, sizeof(hidlBlobHeader));

    // Check that the blob is indeed the jpeg blob id.
    if (hidlBlobHeader.jpeg_blob_id != CAMERA_JPEG_BLOB_ID) {
        ALOGE("%s, jpeg blob id %d is not correct", __FUNCTION__, hidlBlobHeader.jpeg_blob_id);
        return BAD_VALUE;
    }

    // Retrieve id and blob size
    CameraBlobId blobId = static_cast<CameraBlobId>(hidlBlobHeader.jpeg_blob_id);
    uint32_t blobSizeBytes = hidlBlobHeader.jpeg_size;

    if (blobSizeBytes > (bufferSize - sizeof(camera_jpeg_blob_t))) {
        ALOGE("%s, blobSize in HIDL jpeg blob : %d is corrupt, buffer size %" PRIu32, __FUNCTION__,
                  blobSizeBytes, graphicBuffer->getWidth());
    }

    uint8_t *aidlHeaderStart =
            static_cast<uint8_t*>(mapped) + bufferSize - sizeof(CameraBlob);

    if (blobSizeBytes > bufferSize - sizeof(CameraBlob)) {
        ALOGE("%s, jpeg blob with size %d , buffer size %" PRIu32 " not large enough to fit"
                " AIDL camera blob without corrupting jpeg", __FUNCTION__, blobSizeBytes,
                graphicBuffer->getWidth());
        return BAD_VALUE;
    }

    // Fill in JPEG header
    CameraBlob aidlHeader = {
            .blobId = blobId,
            .blobSizeBytes = static_cast<int32_t>(blobSizeBytes)
    };
    memcpy(aidlHeaderStart, &aidlHeader, sizeof(CameraBlob));
    return OK;
}

int main(){
 {auto b=std::make_shared<GraphicBuffer>(64);b->lockResult=-11;{GraphicBufferLocker guard(b);void *data=nullptr;assert(guard.lockAsync(1,&data,-1)==-11);}assert(b->unlocks==0);}
 Camera3OutputStream stream;
 for(uint32_t capacity:{64u,65u,128u}) {
  GraphicBuffer b(capacity);camera_jpeg_blob_t blob{CAMERA_JPEG_BLOB_ID,20};memcpy(b.bytes.data()+capacity-sizeof(blob),&blob,sizeof(blob));
  assert(stream.fixUpHidlJpegBlobHeader(&b,-1)==OK);
  assert(b.locks==1 && b.unlocks==1 && !b.locked);
  CameraBlob converted{};memcpy(&converted,b.bytes.data()+capacity-sizeof(converted),sizeof(converted));
  assert(converted.blobId==CameraBlobId::Jpeg && converted.blobSizeBytes==20);
  for(unsigned i=0;i<20;i++)assert(b.bytes[i]==0xA5);
 }
 for(uint32_t size:{57u,65u,UINT32_MAX}){
  GraphicBuffer b(64);camera_jpeg_blob_t blob{CAMERA_JPEG_BLOB_ID,size};memcpy(b.bytes.data()+64-sizeof(blob),&blob,sizeof(blob));
  auto before=b.bytes;assert(stream.fixUpHidlJpegBlobHeader(&b,-1)==BAD_VALUE);assert(b.unlocks==1 && !b.locked && b.bytes==before);
 }
 {GraphicBuffer b(64);camera_jpeg_blob_t blob{0,20};memcpy(b.bytes.data()+64-sizeof(blob),&blob,sizeof(blob));assert(stream.fixUpHidlJpegBlobHeader(&b,-1)==BAD_VALUE);assert(b.unlocks==1 && !b.locked);}
 for(uint32_t capacity:{0u,1u,7u}){GraphicBuffer b(capacity);assert(stream.fixUpHidlJpegBlobHeader(&b,-1)==BAD_VALUE);assert(b.unlocks==1 && !b.locked);}
 {GraphicBuffer b(64);b.lockResult=-11;assert(stream.fixUpHidlJpegBlobHeader(&b,-1)==-11);assert(b.unlocks==0);}
 assert(stream.fixUpHidlJpegBlobHeader(nullptr,-1)==BAD_VALUE);
 puts("Production JPEG conversion/locker: balanced unlock, lock failure, corrupt/unaligned/tiny buffers passed");
}
