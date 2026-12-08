from pathlib import Path
import subprocess
import tempfile

source = Path('/home/debian/osprey-port/libcamera-osprey/src/android/jpeg/encoder_libjpeg.cpp').read_text()
legacy = source[source.index('void EncoderLibJpeg::compressNV('):source.index('int EncoderLibJpeg::compressNVRaw(')]
raw = source[source.index('int EncoderLibJpeg::compressNVRaw('):source.index('int EncoderLibJpeg::encode(Camera3RequestDescriptor')]
helpers = source[source.index('constexpr uint8_t expandJpegLuma'):source.index('struct JPEGPixelFormatInfo')]
header = r'''
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cerrno>
#include <cassert>
#include <algorithm>
#include <array>
#include <chrono>
#include <span>
#include <vector>
#include <jpeglib.h>
#include <libyuv/planar_functions.h>
#include <libyuv/convert_from_argb.h>
struct Info {
    struct Plane { unsigned verticalSubSampling; } planes[2] = {{1}, {2}};
    unsigned stride(unsigned width, unsigned) { return width; }
};
class EncoderLibJpeg {
public:
    jpeg_compress_struct compress_{};
    unsigned strides_[2]{};
    bool nvSwap_{};
    bool limitedRange_{};
    Info info;
    Info *pixelFormatInfo_ = &info;
    void compressNV(const std::vector<std::span<uint8_t>> &);
    int compressNVRaw(const std::vector<std::span<uint8_t>> &);
    bool validNVRaw(const std::vector<std::span<uint8_t>> &) const;
};
'''
tests = r'''
std::vector<uint8_t> encode(unsigned w, unsigned h, unsigned stride, bool swap,
                           bool raw, unsigned quality, std::vector<uint8_t> &y, std::vector<uint8_t> &uv, bool limited=false) {
    EncoderLibJpeg encoder;
    jpeg_error_mgr errors;
    encoder.compress_.err = jpeg_std_error(&errors);
    jpeg_create_compress(&encoder.compress_);
    encoder.compress_.image_width = w;
    encoder.compress_.image_height = h;
    encoder.compress_.in_color_space = JCS_YCbCr;
    encoder.compress_.input_components = 3;
    jpeg_set_defaults(&encoder.compress_);
    jpeg_set_quality(&encoder.compress_, quality, TRUE);
    encoder.compress_.raw_data_in = raw;
    encoder.strides_[0] = encoder.strides_[1] = stride;
    encoder.nvSwap_ = swap;
    encoder.limitedRange_ = limited;
    unsigned char *output = nullptr;
    unsigned long length = 0;
    jpeg_mem_dest(&encoder.compress_, &output, &length);
    jpeg_start_compress(&encoder.compress_, TRUE);
    std::vector<std::span<uint8_t>> planes{y, uv};
    if (raw) assert(encoder.compressNVRaw(planes) == 0);
    else encoder.compressNV(planes);
    jpeg_finish_compress(&encoder.compress_);
    std::vector<uint8_t> result(output, output + length);
    free(output);
    jpeg_destroy_compress(&encoder.compress_);
    return result;
}
std::vector<uint8_t> decode(const std::vector<uint8_t> &jpeg) {
    jpeg_decompress_struct decoder{};
    jpeg_error_mgr errors;
    decoder.err = jpeg_std_error(&errors);
    jpeg_create_decompress(&decoder);
    jpeg_mem_src(&decoder, jpeg.data(), jpeg.size());
    assert(jpeg_read_header(&decoder, TRUE) == JPEG_HEADER_OK);
    jpeg_start_decompress(&decoder);
    const size_t stride = decoder.output_width * decoder.output_components;
    std::vector<uint8_t> pixels(stride * decoder.output_height);
    while (decoder.output_scanline < decoder.output_height) {
        JSAMPROW row = pixels.data() + decoder.output_scanline * stride;
        assert(jpeg_read_scanlines(&decoder, &row, 1) == 1);
    }
    jpeg_finish_decompress(&decoder);
    jpeg_destroy_decompress(&decoder);
    return pixels;
}
void checkInvalid() {
    EncoderLibJpeg encoder;
    encoder.compress_.image_width = encoder.compress_.image_height = 2;
    encoder.strides_[0] = encoder.strides_[1] = 2;
    std::vector<uint8_t> y(4), uv(2);
    assert(encoder.compressNVRaw({y}) == -EINVAL);
    assert(encoder.compressNVRaw({std::span(y).first(3), uv}) == -EINVAL);
    assert(encoder.compressNVRaw({y, std::span(uv).first(1)}) == -EINVAL);
    encoder.strides_[0] = 1;
    assert(encoder.compressNVRaw({y, uv}) == -EINVAL);
}
int main() {
    checkInvalid();
    assert(expandJpegLuma(16)==0 && expandJpegLuma(235)==255);
    assert(expandJpegChroma(128)==128);
    for(int sample=1;sample<256;++sample) {
        assert(expandJpegLuma(sample)>=expandJpegLuma(sample-1));
        assert(expandJpegChroma(sample)>=expandJpegChroma(sample-1));
    }
    for(auto colour:std::array<std::array<uint8_t,3>,6>{{
        {0,0,0},{255,255,255},{128,128,128},{255,0,0},{0,255,0},{0,0,255}}}) {
        std::vector<uint8_t> argb(8*8*4),y(64),uv(32);
        for(int i=0;i<64;++i) {argb[i*4]=colour[2];argb[i*4+1]=colour[1];argb[i*4+2]=colour[0];argb[i*4+3]=255;}
        assert(libyuv::ARGBToNV12(argb.data(),32,y.data(),8,uv.data(),8,8,8)==0);
        auto corrected=decode(encode(8,8,8,false,true,100,y,uv,true));
        for(int i=0;i<64;++i) for(int c=0;c<3;++c) assert(std::abs(int(corrected[i*3+c])-colour[c])<=3);
    }
    for (auto [w, h] : std::array<std::pair<unsigned, unsigned>, 6>{{
        {2, 2}, {10, 6}, {16, 16}, {18, 10}, {1272, 720}, {4152, 3120}}}) {
        for (bool swap : {false, true})
         for (bool limited : {false, true})
          for (unsigned quality : {70, 90, 95, 100}) {
            const unsigned stride = (w + 31) & ~31U;
            std::vector<uint8_t> y((h - 1) * stride + w);
            std::vector<uint8_t> uv((h / 2 - 1) * stride + w);
            for (unsigned r = 0; r < h; ++r)
                for (unsigned c = 0; c < w; ++c) y[r * stride + c] = (r * 7 + c * 3) % 220 + 16;
            for (unsigned r = 0; r < h / 2; ++r)
                for (unsigned c = 0; c < w; ++c) uv[r * stride + c] = 64 + (r * 5 + c * 11) % 128;
            auto start = std::chrono::steady_clock::now();
            auto old = encode(w, h, stride, swap, false, quality, y, uv, limited);
            auto middle = std::chrono::steady_clock::now();
            auto fast = encode(w, h, stride, swap, true, quality, y, uv, limited);
            auto end = std::chrono::steady_clock::now();
            assert(decode(old) == decode(fast));
            printf("%ux%u NV%s q%u decoded pixels equal, old/raw %lld/%lld us\n", w, h,
                   swap ? "21" : "12", quality,
                   (long long)std::chrono::duration_cast<std::chrono::microseconds>(middle-start).count(),
                   (long long)std::chrono::duration_cast<std::chrono::microseconds>(end-middle).count());
        }
    }
}
'''
with tempfile.TemporaryDirectory(prefix='osprey-jpeg-') as directory:
    cpp = Path(directory) / 'check.cpp'
    binary = Path(directory) / 'check'
    cpp.write_text(header + helpers + legacy + raw + tests)
    subprocess.run(['c++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=address,undefined', str(cpp), '-ljpeg', '-lyuv', '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
