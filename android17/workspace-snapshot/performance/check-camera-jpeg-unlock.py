from pathlib import Path
import subprocess

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
root = base/'lineage/frameworks/av/services/camera/libcameraservice/device3'
def locker(s):
    a=s.index('class GraphicBufferLocker {')
    return s[a:s.index('\n};',a)+3]
def convert(s):
    a=s.index('status_t Camera3OutputStream::fixUpHidlJpegBlobHeader(')
    return s[a:s.index('\nbool Camera3OutputStream::processRemovedConsumerLocked(',a)]

prefix = r'''#include <cassert>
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
'''
tests = r'''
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
'''
header=(root/'Camera3StreamInterface.h').read_text()
body=(root/'Camera3OutputStream.cpp').read_text()
code=prefix+locker(header)+'\n'+convert(body)+tests
p=perf/'check-camera-jpeg-unlock.cpp'
p.write_text(code)
compiler=['/usr/bin/c++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-fsanitize=address,undefined']
subprocess.run([*compiler,str(p),'-o','/tmp/check-camera-jpeg-unlock'],check=True)
subprocess.run(['/tmp/check-camera-jpeg-unlock'],check=True)
for label,h,b,expected in [
    ('old-locker',(perf/'Camera3StreamInterface-before-unlock.h').read_text(),body,'guard.lockAsync'),
    ('old-converter',header,(perf/'Camera3OutputStream-before-unlock.cpp').read_text(),'b.locks==1')]:
    q=Path('/tmp/check-camera-'+label+'.cpp')
    q.write_text(prefix+locker(h)+'\n'+convert(b)+tests)
    subprocess.run([*compiler,str(q),'-o',str(q.with_suffix(''))],check=True)
    result=subprocess.run([str(q.with_suffix(''))],capture_output=True,text=True)
    assert result.returncode!=0 and expected in result.stderr,(label,result.returncode,result.stderr)
    print(label+' rejected by the expected regression assertion')
ndk=base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(ndk),'-std=c++20','-O2','-Wall','-Wextra','-Werror','-static-libstdc++',str(p),'-o',str(perf/'check-camera-jpeg-unlock')],check=True)
