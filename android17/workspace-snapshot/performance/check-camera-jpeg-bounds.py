"""Exercise production JPEG encode/output logic with bounded spans and reuse."""
from pathlib import Path
import subprocess
import tempfile

base=Path('/home/debian/osprey-port/libcamera-osprey')
source=(base/'src/android/jpeg/encoder_libjpeg.cpp').read_text()
manager=source[source.index('class JpegDestination'):source.index('constexpr uint8_t expandJpegLuma')]
helpers=source[source.index('constexpr uint8_t expandJpegLuma'):source.index('struct JPEGPixelFormatInfo')]
methods=source[source.index('void EncoderLibJpeg::compressRGB('):]

# Standalone codec checks exercise the fallback algorithm; IPC has its own device checks.
if 'jpegabi::encode' in methods:
    dispatch = methods.index('    if (raw420_ && size_t(compress_.image_width)')
    fallback = methods.index('    return encode(frame.planes(), target, exifData, quality);', dispatch)
    methods = methods[:dispatch] + methods[fallback:]
    assert 'jpegabi::encode' not in methods

header=r'''
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cerrno>
#include <cassert>
#include <algorithm>
#include <array>
#include <chrono>
#include <span>
#include <vector>
#include <limits>
#include <memory>
#include <new>
#include <pthread.h>
#include <jpeglib.h>
#include <libyuv/planar_functions.h>
#include <libcamera/base/utils.h>
using namespace libcamera;
struct QuietLog { template<typename T> QuietLog &operator<<(const T &) { return *this; } };
#define LOG(a,b) QuietLog{}
struct Info {
    struct Plane { unsigned verticalSubSampling; } planes[2]={{1},{2}};
    unsigned count=1;
    unsigned numPlanes() const { return count; }
    unsigned stride(unsigned width,unsigned) const { return width; }
};
struct SourceBuffer { std::vector<std::span<uint8_t>> data; bool valid=true; };
struct CameraBuffer {
    std::span<uint8_t> data;
    std::span<uint8_t> plane(unsigned) { return data; }
    size_t jpegBufferSize(size_t maximum) { return std::min(data.size(),maximum); }
};
struct MappedFrameBuffer {
    enum class MapFlag { Read };
    SourceBuffer *source;
    MappedFrameBuffer(SourceBuffer *s,MapFlag):source(s) {}
    bool isValid() { return source->valid; }
    int error() { return -EIO; }
    auto &planes() { return source->data; }
};
struct camera3_jpeg_blob { uint16_t id; uint32_t size; };
struct Camera3RequestDescriptor { struct StreamBuffer { SourceBuffer *srcBuffer; CameraBuffer *dstBuffer; }; };
class EncoderLibJpeg {
public:
    jpeg_compress_struct compress_{};
    jpeg_error_mgr errors{};
    Info info;
    const Info *pixelFormatInfo_=&info;
    size_t maxJpegBufferSize_=std::numeric_limits<size_t>::max();
    unsigned strides_[2]{};
    bool raw420_=false,nv_=false,nvSwap_=false,limitedRange_=false;
    EncoderLibJpeg(unsigned width=0,unsigned height=0) {
        compress_.err=jpeg_std_error(&errors);jpeg_create_compress(&compress_);
        compress_.image_width=width;compress_.image_height=height;
        compress_.in_color_space=JCS_RGB;compress_.input_components=3;
        jpeg_set_defaults(&compress_);strides_[0]=width*3;
    }
    ~EncoderLibJpeg() { jpeg_destroy_compress(&compress_); }
    void compressRGB(const std::vector<std::span<uint8_t>> &);
    void compressNV(const std::vector<std::span<uint8_t>> &);
    int compressNVRaw(const std::vector<std::span<uint8_t>> &);
    bool validNVRaw(const std::vector<std::span<uint8_t>> &) const;
    int encodeParallel(const std::vector<std::span<uint8_t>> &,std::span<uint8_t>,std::span<const uint8_t>,unsigned);
    int encode(Camera3RequestDescriptor::StreamBuffer *,std::span<const uint8_t>,unsigned);
    int encode(const std::vector<std::span<uint8_t>> &,std::span<uint8_t>,std::span<const uint8_t>,unsigned);
};
'''
tests=r'''
int main() {
    std::vector<uint8_t> rgb(64*64*3);
    uint32_t random=1;
    for(auto &v:rgb) { random=random*1664525+1013904223;v=random>>24; }
    std::vector<std::span<uint8_t>> planes{rgb};
    EncoderLibJpeg old(64,64);
    unsigned char *memory=nullptr;unsigned long length=0;
    jpeg_mem_dest(&old.compress_,&memory,&length);
    jpeg_set_quality(&old.compress_,90,TRUE);jpeg_start_compress(&old.compress_,TRUE);
    old.compressRGB(planes);jpeg_finish_compress(&old.compress_);
    std::vector<uint8_t> reference(memory,memory+length);free(memory);
    EncoderLibJpeg encoder(64,64);
    for(size_t capacity:std::vector<size_t>{0,1,16,256,reference.size()-1,reference.size(),reference.size()+1,reference.size()+13}) {
        std::vector<uint8_t> out(capacity+16,0x5a);
        const int size=encoder.encode(planes,std::span(out).subspan(8,capacity),{},90);
        assert(size==(capacity==0?-EINVAL:(capacity<reference.size()?-ENOSPC:int(reference.size()))));
        assert(std::all_of(out.begin(),out.begin()+8,[](uint8_t b){return b==0x5a;}));
        assert(std::all_of(out.end()-8,out.end(),[](uint8_t b){return b==0x5a;}));
        if(size>0) assert(std::equal(reference.begin(),reference.end(),out.begin()+8));
        assert(encoder.compress_.dest==nullptr);
    }
    std::vector<uint8_t> out(reference.size()+16,0x5a);
    assert(encoder.encode({},out,{},90)==-EINVAL);
    assert(encoder.encode(planes,out,{},101)==-EINVAL);
    std::vector<uint8_t> oversizedExif(65534,0);
    assert(encoder.encode(planes,out,oversizedExif,90)==-E2BIG);
    encoder.compress_.image_width=0;assert(encoder.encode(planes,out,{},90)==-EINVAL);
    encoder.compress_.image_width=JPEG_MAX_DIMENSION+1;assert(encoder.encode(planes,out,{},90)==-EINVAL);
    encoder.compress_.image_width=64;
    SourceBuffer src{planes};CameraBuffer dst{out};Camera3RequestDescriptor::StreamBuffer stream{&src,&dst};
    encoder.maxJpegBufferSize_=reference.size()+sizeof(camera3_jpeg_blob)-1;
    assert(encoder.encode(&stream,{},90)==-ENOSPC);
    assert(std::all_of(out.begin()+reference.size()-1,out.end(),[](uint8_t b){return b==0x5a;}));
    encoder.maxJpegBufferSize_=reference.size()+sizeof(camera3_jpeg_blob);
    assert(encoder.encode(&stream,{},90)==int(reference.size()));
    assert(std::equal(reference.begin(),reference.end(),out.begin()));
    encoder.maxJpegBufferSize_=sizeof(camera3_jpeg_blob);assert(encoder.encode(&stream,{},90)==-ENOSPC);
    src.valid=false;assert(encoder.encode(&stream,{},90)==-EIO);
    EncoderLibJpeg nv(32,32);
    nv.info.count=2;nv.nv_=nv.raw420_=nv.limitedRange_=true;
    nv.compress_.in_color_space=JCS_YCbCr;jpeg_set_defaults(&nv.compress_);
    nv.compress_.raw_data_in=TRUE;nv.strides_[0]=nv.strides_[1]=32;
    std::vector<uint8_t> y(32*32,126),uv(32*16,128),large(8192);
    std::vector<std::span<uint8_t>> nvplanes{y,uv};
    const int n=nv.encode(nvplanes,large,{},100);assert(n>0);
    auto expected=std::vector<uint8_t>(large.begin(),large.begin()+n);
    std::vector<uint8_t> shortBuffer(n-1);
    assert(nv.encode(nvplanes,shortBuffer,{},100)==-ENOSPC);
    assert(nv.compress_.dest==nullptr);
    assert(nv.encode(nvplanes,large,{},100)==n);
    assert(std::equal(expected.begin(),expected.end(),large.begin()));
    assert(nv.encode({std::span(y).first(1),uv},large,{},100)==-EINVAL);
    assert(nv.encode(nvplanes,large,{},100)==n);
    std::vector<uint8_t> maximumExif(65533),withExif(70000);
    assert(nv.encode(nvplanes,withExif,maximumExif,100)>65533);
    puts("Production JPEG bounds: exact fit, overflow, canaries, BLOB reserve, validation and repeated recovery passed");
}
'''
with tempfile.TemporaryDirectory() as temp:
    cpp=Path(temp)/'check.cpp';binary=Path(temp)/'check';cpp.write_text(header+manager+helpers+methods+tests)
    subprocess.run(['/usr/bin/c++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-DLIBCAMERA_BASE_PRIVATE',
                    '-I'+str(base/'include'),str(cpp),'-ljpeg','-lyuv','-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
