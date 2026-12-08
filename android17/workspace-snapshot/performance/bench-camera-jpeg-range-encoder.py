"""Compare complete production-extracted JPEG encodes with the row candidate."""
from pathlib import Path
import runpy
import subprocess

perf = Path(__file__).resolve().parent
fixture = runpy.run_path(str(perf/'check-camera-jpeg-bounds.py'))
helpers = fixture['helpers']
candidate = (perf/'jpeg-range-doubling-candidate.inc').read_text()
assert candidate != helpers
rows = helpers.replace('void expandJpegRow(', 'void expandJpegRowOld(')
rows += candidate[candidate.index('void expandJpegRow('):].replace('void expandJpegRow(', 'void expandJpegRowCandidate(')
rows += '''
static bool candidateEnabled;
void expandJpegRow(const uint8_t *src,uint8_t *dst,unsigned width,bool chroma) {
 (candidateEnabled?expandJpegRowCandidate:expandJpegRowOld)(src,dst,width,chroma);
}
'''
tests = r'''
int main() {
 const unsigned width=4152,height=3120;
 EncoderLibJpeg encoder(width,height);
 encoder.info.count=2;encoder.nv_=encoder.raw420_=encoder.limitedRange_=true;
 encoder.compress_.in_color_space=JCS_YCbCr;jpeg_set_defaults(&encoder.compress_);
 encoder.compress_.raw_data_in=TRUE;encoder.strides_[0]=encoder.strides_[1]=width;
 std::vector<uint8_t> y(width*height),uv(width*height/2),output(width*height*2),reference;
 std::vector<std::span<uint8_t>> planes{y,uv};
 uint32_t random=1;
 for(int noise=0;noise<2;++noise) {
  for(unsigned row=0;row<height;++row)for(unsigned col=0;col<width;++col) {
   random=random*1664525+1013904223;
   y[row*width+col]=noise?random>>24:16+(row/8+col/8)%220;
  }
  for(auto &v:uv){random=random*1664525+1013904223;v=noise?random>>24:112+((random>>24)&31);}
  for(int iteration=0;iteration<6;++iteration) {
   long long timing[2];
   for(int order=0;order<2;++order) {
    candidateEnabled=(iteration+order)%2;
    const auto start=std::chrono::steady_clock::now();
    int size=encoder.encode(planes,output,{},90);assert(size>0);
    timing[candidateEnabled]=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
    if(order==0)reference.assign(output.begin(),output.begin()+size);
    else {assert(size==int(reference.size()));assert(std::equal(reference.begin(),reference.end(),output.begin()));}
   }
   printf("noise=%d iteration=%d old-us=%lld candidate-us=%lld bytes=%zu\n",noise,iteration,timing[0],timing[1],reference.size());
  }
 }
 puts("Complete production JPEG output is byte-identical for both inputs and every repeat");
}
'''
cpp = perf/'bench-camera-jpeg-range-encoder.cpp'
cpp.write_text('#include <arm_neon.h>\n'+fixture['header']+fixture['manager']+rows+fixture['methods']+tests)
base = Path('/home/debian/osprey-port')
compiler = base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(compiler), '-std=c++20', '-O2', '-mfpu=neon', '-DLIBCAMERA_BASE_PRIVATE',
                '-I'+str(base/'libcamera-osprey/include'), '-I'+str(base/'lineage/external/libjpeg-turbo'),
                '-I'+str(base/'lineage/external/libyuv/include'), str(cpp), '-static-libstdc++',
                '-L'+str(base/'lineage/out/target/product/osprey/system/vendor/lib'),
                '-ljpeg', '-lyuv', '-o', str(cpp.with_suffix(''))], check=True)
