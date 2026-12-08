"""Measure complete production JPEG encodes with IFAST only at quality <=90."""
from pathlib import Path
import runpy
import subprocess

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
fixture = runpy.run_path(str(perf / 'check-camera-jpeg-bounds.py'))
methods = fixture['methods']
marker = '\tjpeg_set_quality(&compress_, quality, TRUE);'
assert methods.count(marker) == 1
methods = methods.replace(marker, marker + '\n\tcompress_.dct_method = fastDct && quality <= 90 ? JDCT_IFAST : JDCT_ISLOW;')
tests = r'''
#include <fstream>
int main(int argc,char **argv) {
 assert(argc==2);
 const unsigned width=4152,height=3120;
 EncoderLibJpeg encoder(width,height);
 encoder.info.count=2;encoder.nv_=encoder.raw420_=encoder.limitedRange_=true;
 encoder.compress_.in_color_space=JCS_YCbCr;jpeg_set_defaults(&encoder.compress_);
 encoder.compress_.raw_data_in=TRUE;encoder.strides_[0]=encoder.strides_[1]=width;
 std::vector<uint8_t> source(size_t(width)*height*3/2),output(size_t(width)*height*2);
 std::ifstream input(argv[1],std::ios::binary);input.read(reinterpret_cast<char*>(source.data()),source.size());assert(input.gcount()==std::streamsize(source.size()));
 std::vector<std::span<uint8_t>> planes{std::span(source).first(size_t(width)*height),std::span(source).subspan(size_t(width)*height)};
 for(unsigned quality:{90U,95U}) {
  std::vector<uint8_t> reference;
  for(unsigned iteration=0;iteration<8;++iteration) {
   long long timing[2]{};
   for(unsigned order=0;order<2;++order) {
    fastDct=(iteration+order)%2;
    auto start=std::chrono::steady_clock::now();
    int size=encoder.encode(planes,output,{},quality);assert(size>0);
    timing[fastDct]=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
    if(quality==95) {
     if(!fastDct)reference.assign(output.begin(),output.begin()+size);
     else if(!reference.empty()){assert(size==int(reference.size()));assert(std::equal(reference.begin(),reference.end(),output.begin()));}
    }
    if(iteration==0) {
     std::ofstream file(std::string("/data/local/tmp/dct-")+std::to_string(quality)+(fastDct?"-fast.jpg":"-accurate.jpg"),std::ios::binary);
     file.write(reinterpret_cast<char*>(output.data()),size);assert(file.good());
    }
   }
   printf("quality=%u iteration=%u accurate_us=%lld fast_us=%lld\n",quality,iteration,timing[0],timing[1]);fflush(stdout);
  }
 }
}
'''
cpp = perf / 'bench-camera-jpeg-dct.cpp'
cpp.write_text('#ifdef __ARM_NEON\n#include <arm_neon.h>\n#endif\n' + fixture['header'] + fixture['manager'] + fixture['helpers'] + '\nstatic bool fastDct;\n' + methods + tests)
compiler = base / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi29-clang++'
subprocess.run([str(compiler), '-std=c++20', '-O2', '-mfpu=neon', '-DLIBCAMERA_BASE_PRIVATE', '-I'+str(base/'libcamera-osprey/include'), '-I'+str(base/'lineage/external/libjpeg-turbo'), '-I'+str(base/'lineage/external/libyuv/include'), str(cpp), '-static-libstdc++', '-L'+str(base/'lineage/out/target/product/osprey/system/vendor/lib'), '-ljpeg', '-lyuv', '-pthread', '-o', str(cpp.with_suffix(''))], check=True)
