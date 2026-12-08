"""Build the current production JPEG algorithm for an isolated ARM32/ARM64 comparison."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import ast, re, subprocess
base=Path('/home/debian/osprey-port'); root=base/'lineage'
perf=Path(__file__).resolve().parent; build=base/'camera-jpeg64-bench';build.mkdir(exist_ok=True)
ndk=base/'android-ndk-r27d'; llvm=ndk/'toolchains/llvm/prebuilt/linux-x86_64/bin'
jpeg=root/'external/libjpeg-turbo'; bp=(jpeg/'Android.bp').read_text()
common=re.findall(r'"([^"]+\.c)"',bp.split('    srcs: [',1)[1].split(']',1)[0])
arm64=bp.split('        arm64: {',1)[1].split('        x86:',1)[0]
sources=common+re.findall(r'"([^"]+\.c)"',arm64)
assert len(sources)>60 and len(sources)==len(set(sources))
def compile_source(name):
 obj=build/(name.replace('/','_')+'.o')
 subprocess.run([str(llvm/'aarch64-linux-android35-clang'),'-O3','-DWITH_SIMD','-DNO_GETENV','-DNEON_INTRINSICS','-fstrict-aliasing','-I'+str(jpeg),'-I'+str(jpeg/'simd/arm'),'-c',str(jpeg/name),'-o',str(obj)],check=True)
 return str(obj)
with ThreadPoolExecutor(max_workers=4) as pool: objects=list(pool.map(compile_source,sources))
subprocess.run([str(llvm/'llvm-ar'),'rcs',str(build/'libjpeg.a'),*objects],check=True)
yuvbuild=build/'yuv'
subprocess.run(['cmake','-S',str(root/'external/libyuv'),'-B',str(yuvbuild),'-G','Unix Makefiles','-DCMAKE_TOOLCHAIN_FILE='+str(ndk/'build/cmake/android.toolchain.cmake'),'-DANDROID_ABI=arm64-v8a','-DANDROID_PLATFORM=android-35','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_POLICY_VERSION_MINIMUM=3.5'],check=True)
subprocess.run(['cmake','--build',str(yuvbuild),'--target','yuv','-j4'],check=True)
tree=ast.parse((perf/'check-camera-jpeg-bounds.py').read_text())
header=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='header' for t in n.targets))
s=(base/'libcamera-osprey/src/android/jpeg/encoder_libjpeg.cpp').read_text()
manager=s[s.index('class JpegDestination'):s.index('constexpr uint8_t expandJpegLuma')]
helpers=s[s.index('constexpr uint8_t expandJpegLuma'):s.index('struct JPEGPixelFormatInfo')]
methods=s[s.index('void EncoderLibJpeg::compressRGB('):]

# Standalone codec checks exercise the fallback algorithm; IPC has its own device checks.
if 'jpegabi::encode' in methods:
    dispatch = methods.index('    if (raw420_ && size_t(compress_.image_width)')
    fallback = methods.index('    return encode(frame.planes(), target, exifData, quality);', dispatch)
    methods = methods[:dispatch] + methods[fallback:]
    assert 'jpegabi::encode' not in methods

main=r'''
int main(int argc,char **argv) {
 assert(argc==3);
 constexpr unsigned width=4152,height=3120,stride=4224;
 std::vector<uint8_t> frame(size_t(stride)*height*3/2),output(size_t(width)*height*3);
 FILE *f=fopen(argv[1],"rb");assert(f);assert(fread(frame.data(),1,frame.size(),f)==frame.size());assert(fgetc(f)==EOF);fclose(f);
 EncoderLibJpeg encoder(width,height);
 encoder.info.count=2;encoder.nv_=encoder.raw420_=encoder.limitedRange_=true;
 encoder.compress_.in_color_space=JCS_YCbCr;jpeg_set_defaults(&encoder.compress_);
 encoder.compress_.raw_data_in=TRUE;encoder.strides_[0]=encoder.strides_[1]=stride;
 std::vector<std::span<uint8_t>> planes{std::span(frame).first(size_t(stride)*height),std::span(frame).subspan(size_t(stride)*height)};
 std::vector<uint8_t> reference;
 for(int iteration=0;iteration<8;++iteration){
  const auto start=std::chrono::steady_clock::now();
  const int n=encoder.encode(planes,output,{},95);assert(n>0);
  const auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
  if(reference.empty())reference.assign(output.begin(),output.begin()+n);
  else {assert(n==int(reference.size()));assert(std::equal(reference.begin(),reference.end(),output.begin()));}
  printf("iteration=%d us=%lld bytes=%d\n",iteration,(long long)us,n);fflush(stdout);
 }
 f=fopen(argv[2],"wb");assert(f);assert(fwrite(reference.data(),1,reference.size(),f)==reference.size());assert(!fclose(f));
}
'''
cpp=perf/'bench-camera-jpeg-abi.cpp';cpp.write_text('#include <arm_neon.h>\n'+header+manager+helpers+methods+main)
flags=['-std=c++20','-O2','-DLIBCAMERA_BASE_PRIVATE','-I'+str(base/'libcamera-osprey/include'),'-I'+str(jpeg),'-I'+str(root/'external/libyuv/include'),str(cpp)]
subprocess.run([str(llvm/'aarch64-linux-android35-clang++'),*flags,str(build/'libjpeg.a'),str(yuvbuild/'libyuv.a'),'-static','-o',str(perf/'bench-camera-jpeg-abi64')],check=True)
subprocess.run([str(llvm/'armv7a-linux-androideabi24-clang++'),*flags,'-mfpu=neon','-static-libstdc++','-L'+str(root/'out/target/product/osprey/system/vendor/lib'),'-ljpeg','-lyuv','-o',str(perf/'bench-camera-jpeg-abi32')],check=True)
print('Built identical production-extracted encode paths for both ISAs',flush=True)
