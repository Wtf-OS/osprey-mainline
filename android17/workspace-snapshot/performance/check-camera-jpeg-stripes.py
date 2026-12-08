"""Exercise production parallel JPEG, output bounds, metadata and fallback paths."""
from pathlib import Path
import ast
import runpy
import subprocess

perf = Path(__file__).resolve().parent
fixture = runpy.run_path(str(perf/'check-camera-jpeg-bounds.py'))
tree = ast.parse((perf/'bench-camera-jpeg-stripes.py').read_text())
prototype = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'tests' for t in n.targets))
decode = prototype[prototype.index('std::vector<uint8_t> decode('):prototype.index('int main(')]
methods = fixture['methods']
allocation = 'new (std::nothrow) uint8_t[capacity]'
assert methods.count(allocation) == 1
methods = methods.replace(allocation, 'testStripBuffer(capacity)').replace('pthread_create(', 'testThreadCreate(')
assert methods.count('size_t(4 * 1024 * 1024)') == 1
methods = methods.replace('size_t(4 * 1024 * 1024)', 'workspaceLimit')
wrappers = r'''
#include <atomic>
static std::atomic<bool> failBuffers=false,failThreads=false;
static std::atomic<int> failBufferAt=0;
static std::atomic<int> bufferCalls=0,threadCalls=0;
static size_t workspaceLimit=4*1024*1024;
uint8_t *testStripBuffer(size_t capacity){assert(capacity<=4*1024*1024);const int call=++bufferCalls;return failBuffers||(failBufferAt&&call==failBufferAt)?nullptr:new(std::nothrow)uint8_t[capacity];}
int testThreadCreate(pthread_t *thread,const pthread_attr_t *attr,void*(*worker)(void*),void *arg){
 ++threadCalls;return failThreads?EAGAIN:pthread_create(thread,attr,worker,arg);
}
'''
tests = r'''
void configure(EncoderLibJpeg &encoder,unsigned width,unsigned height,unsigned stride,bool swap,bool limited){
 encoder.compress_.image_width=width;encoder.compress_.image_height=height;
 encoder.compress_.in_color_space=JCS_YCbCr;encoder.compress_.input_components=3;jpeg_set_defaults(&encoder.compress_);
 encoder.compress_.raw_data_in=TRUE;encoder.info.count=2;encoder.raw420_=encoder.nv_=true;
 encoder.nvSwap_=swap;encoder.limitedRange_=limited;encoder.strides_[0]=encoder.strides_[1]=stride;
}
std::vector<uint8_t> serial(EncoderLibJpeg &encoder,const std::vector<std::span<uint8_t>>&planes,
                           std::span<const uint8_t> exif,unsigned quality){
 unsigned char *memory=nullptr;unsigned long size=0;jpeg_mem_dest(&encoder.compress_,&memory,&size);
 jpeg_set_quality(&encoder.compress_,quality,TRUE);jpeg_start_compress(&encoder.compress_,TRUE);
 if(!exif.empty())jpeg_write_marker(&encoder.compress_,JPEG_APP0+1,exif.data(),exif.size());
 assert(!encoder.compressNVRaw(planes));jpeg_finish_compress(&encoder.compress_);
 std::vector<uint8_t> bytes(memory,memory+size);free(memory);return bytes;
}
void checkExif(const std::vector<uint8_t>&bytes,std::span<const uint8_t> exif){
 int count=0;
 for(size_t p=2;p+4<bytes.size();){
  assert(bytes[p]==0xff);const unsigned marker=bytes[p+1];p+=2;
  const unsigned length=(unsigned(bytes[p])<<8)|bytes[p+1];assert(length>=2&&p+length<=bytes.size());
  if(marker==JPEG_APP0+1){++count;assert(length==exif.size()+2);assert(std::equal(exif.begin(),exif.end(),bytes.begin()+p+2));}
  if(marker==0xda)break;
  p+=length;
 }
 assert(count==(!exif.empty()?1:0));
}
int main(){
 struct Case{unsigned width,height,stride,quality;bool swap,limited,noise=false;};
 const std::vector<Case> cases={{16,16,16,0,false,false},{33,35,40,100,true,true},
  {1280,720,1296,1,true,false},{4152,3119,4160,95,true,true},{4152,3120,4160,90,false,true},
  {2560,3200,2568,90,false,true,true}};
 const std::vector<uint8_t> exif={'E','x','i','f',0,0,'I','I',42,0,8,0,0,0,0,0,0,0,0,0};
 for(const auto &c:cases){
  std::vector<uint8_t> y(size_t(c.height-1)*c.stride+c.width,0x71);
  std::vector<uint8_t> uv(size_t((c.height+1)/2-1)*c.stride+((c.width+1)/2)*2,0x8c);
  uint32_t random=1;
  for(unsigned row=0;row<c.height;++row)for(unsigned col=0;col<c.width;++col){random=random*1664525+1013904223;y[size_t(row)*c.stride+col]=c.noise?random>>24:16+(row/8+col/8)%220;}
  if(c.noise)for(auto &value:uv){random=random*1664525+1013904223;value=random>>24;}
  std::vector<std::span<uint8_t>> planes{y,uv};
  EncoderLibJpeg baseline;configure(baseline,c.width,c.height,c.stride,c.swap,c.limited);
  const auto reference=serial(baseline,planes,exif,c.quality);const auto pixels=decode(reference,c.width,c.height);
  EncoderLibJpeg encoder;configure(encoder,c.width,c.height,c.stride,c.swap,c.limited);
  std::vector<uint8_t> output(size_t(c.width)*c.height*3+131072);
  bufferCalls=0;
  int size=encoder.encodeParallel(planes,output,exif,c.quality);assert(size>0&&encoder.compress_.dest==nullptr);
  if(c.noise)assert(bufferCalls>4);
  std::vector<uint8_t> expected(output.begin(),output.begin()+size);decode(expected,c.width,c.height,&pixels);checkExif(expected,exif);
  for(size_t capacity:std::vector<size_t>{0,1,16,expected.size()-1,expected.size(),expected.size()+1}){
   std::vector<uint8_t> guarded(capacity+16,0x5a);auto dest=std::span(guarded).subspan(8,capacity);
   int result=encoder.encodeParallel(planes,dest,exif,c.quality);
   assert(capacity<expected.size()?result<0:result==int(expected.size()));
   assert(std::all_of(guarded.begin(),guarded.begin()+8,[](auto b){return b==0x5a;}));
   assert(std::all_of(guarded.end()-8,guarded.end(),[](auto b){return b==0x5a;}));
   if(result>0)assert(std::equal(expected.begin(),expected.end(),dest.begin()));
   else assert(std::all_of(dest.begin(),dest.end(),[](auto b){return b==0x5a;}));
  }
  failThreads=true;threadCalls=0;
  size=encoder.encodeParallel(planes,output,exif,c.quality);assert(size==int(expected.size()));
  assert(std::equal(expected.begin(),expected.end(),output.begin()));failThreads=false;
  if(c.width==4152&&c.height==3120){
   assert(threadCalls==3);failBuffers=true;bufferCalls=0;
   size=encoder.encode(planes,output,exif,c.quality);assert(size==int(reference.size())&&bufferCalls==4);
   assert(std::equal(reference.begin(),reference.end(),output.begin()));assert(encoder.compress_.dest==nullptr);
   failBuffers=false;
   workspaceLimit=128;
   size=encoder.encode(planes,output,exif,c.quality);assert(size==int(reference.size()));
   assert(std::equal(reference.begin(),reference.end(),output.begin()));workspaceLimit=4*1024*1024;
   failBufferAt=2;bufferCalls=0;
   size=encoder.encode(planes,output,exif,c.quality);assert(size==int(reference.size())&&bufferCalls>=4);
   assert(std::equal(reference.begin(),reference.end(),output.begin()));failBufferAt=0;
   size=encoder.encode(planes,output,exif,c.quality);assert(size==int(expected.size()));
   assert(std::equal(expected.begin(),expected.end(),output.begin()));
   SourceBuffer src{planes};CameraBuffer dst{output};Camera3RequestDescriptor::StreamBuffer stream{&src,&dst};
   encoder.maxJpegBufferSize_=expected.size()+sizeof(camera3_jpeg_blob);
   assert(encoder.encode(&stream,exif,c.quality)==int(expected.size()));
   assert(encoder.encodeParallel({std::span(y).first(1),uv},output,exif,c.quality)<0);
   assert(encoder.encodeParallel({y,std::span(uv).first(1)},output,exif,c.quality)<0);
   assert(encoder.encodeParallel({std::span<uint8_t>{},uv},output,exif,c.quality)<0);
  }
  printf("Production JPEG strips %ux%u stride=%u quality=%u swap=%d limited=%d pixels/exif/bounds/fallback passed\n",c.width,c.height,c.stride,c.quality,c.swap,c.limited);fflush(stdout);
 }
 // The marker reader accepts only a complete, bounded strip with the expected width/DRI.
 EncoderLibJpeg e;configure(e,32,32,32,false,false);e.compress_.restart_interval=4;
 std::vector<uint8_t> y(1024,100),uv(512,128),out(10000);int n=e.encode({y,uv},out,{},90);assert(n>0);out.resize(n);
 assert(prepareJpegStrip(out,32,32,4)>0);
 auto broken=out;broken.pop_back();assert(prepareJpegStrip(broken,32,32,4)<0);
 broken=out;broken[3]=0;assert(prepareJpegStrip(broken,32,32,4)<0);
 assert(prepareJpegStrip(out,33,32,4)<0);assert(prepareJpegStrip(out,32,32,5)<0);
 broken=out;broken[broken.size()-3]=0xff;assert(prepareJpegStrip(broken,32,32,4)<0);
 std::vector<uint8_t> maximumExif(65533),large(100000);
 n=e.encodeParallel({y,uv},large,maximumExif,90);assert(n>65533);large.resize(n);
 checkExif(large,maximumExif);const auto pixels=decode(out,32,32);decode(large,32,32,&pixels);
 puts("Production JPEG strip marker validation and recovery passed");
}
'''
cpp = perf/'check-camera-jpeg-stripes.cpp'
cpp.write_text('#if defined(__ARM_NEON)\n#include <arm_neon.h>\n#endif\n'+fixture['header']+wrappers+fixture['manager']+fixture['helpers']+methods+decode+tests)
base = Path('/home/debian/osprey-port')
subprocess.run(['c++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-DLIBCAMERA_BASE_PRIVATE','-I'+str(base/'libcamera-osprey/include'),str(cpp),'-ljpeg','-lyuv','-pthread','-o','/tmp/check-camera-jpeg-stripes'],check=True)
subprocess.run(['/tmp/check-camera-jpeg-stripes'],check=True)
compiler = base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(compiler),'-std=c++20','-O2','-mfpu=neon','-DLIBCAMERA_BASE_PRIVATE',
    '-I'+str(base/'libcamera-osprey/include'),'-I'+str(base/'lineage/external/libjpeg-turbo'),
    '-I'+str(base/'lineage/external/libyuv/include'),str(cpp),'-static-libstdc++',
    '-L'+str(base/'lineage/out/target/product/osprey/system/vendor/lib'),'-ljpeg','-lyuv',
    '-pthread','-o',str(cpp.with_suffix(''))],check=True)
