"""Standalone proof: encode aligned MCU strips, join using JPEG restart markers."""
from pathlib import Path
import runpy
import subprocess

perf = Path(__file__).resolve().parent
fixture = runpy.run_path(str(perf/'check-camera-jpeg-bounds.py'))
snapshot = perf/'jpeg-stripes-before-encoder_libjpeg.cpp'
if snapshot.exists():
    frozen = snapshot.read_text()
    fixture['manager'] = frozen[frozen.index('class JpegDestination'):frozen.index('constexpr uint8_t expandJpegLuma')]
    fixture['helpers'] = frozen[frozen.index('constexpr uint8_t expandJpegLuma'):frozen.index('struct JPEGPixelFormatInfo')]
    fixture['methods'] = frozen[frozen.index('void EncoderLibJpeg::compressRGB('):]
tests = r'''
#include <thread>

std::vector<uint8_t> encodeStrip(std::span<uint8_t> y,std::span<uint8_t> uv,
                                unsigned width,unsigned height,unsigned interval) {
 EncoderLibJpeg encoder(width,height);
 encoder.info.count=2;encoder.nv_=encoder.raw420_=encoder.limitedRange_=true;
 encoder.compress_.in_color_space=JCS_YCbCr;jpeg_set_defaults(&encoder.compress_);
 encoder.compress_.raw_data_in=TRUE;encoder.compress_.restart_interval=interval;
 encoder.strides_[0]=encoder.strides_[1]=width;
 std::vector<uint8_t> bytes(size_t(width)*height*2+65536);
 int size=encoder.encode({y,uv},bytes,{},90);assert(size>0);
 bytes.resize(size);return bytes;
}

size_t header(std::vector<uint8_t> &bytes,unsigned height,unsigned interval) {
 assert(bytes.size()>4&&bytes[0]==0xff&&bytes[1]==0xd8);
 assert(bytes[bytes.size()-2]==0xff&&bytes.back()==0xd9);
 bool sof=false,dri=false;
 for(size_t p=2;p+4<=bytes.size();) {
  assert(bytes[p]==0xff);unsigned marker=bytes[p+1];p+=2;
  unsigned length=(bytes[p]<<8)|bytes[p+1];assert(length>=2&&p+length<=bytes.size());
  if(marker==0xc0) {
   assert(length>=8&&bytes[p+2]==8&&!sof);sof=true;
   bytes[p+3]=height>>8;bytes[p+4]=height&255;
  }
  if(marker==0xdd) {assert(length==4&&!dri);dri=true;assert(((unsigned(bytes[p+2])<<8)|bytes[p+3])==interval);}
  if(marker==0xda) {
   assert(sof&&dri);const size_t begin=p+length;
   for(size_t i=begin;i+2<bytes.size();++i) {
    if(bytes[i]==0xff){assert(bytes[i+1]==0);++i;}
   }
   return begin;
  }
  p+=length;
 }
 assert(false);return 0;
}

std::vector<uint8_t> parallel(std::span<uint8_t> y,std::span<uint8_t> uv,unsigned width,unsigned height) {
 const unsigned rows=(height+15)/16,per=(rows+3)/4,band=per*16;
 const unsigned count=(height+band-1)/band,interval=per*((width+15)/16);
 assert(count>=1&&count<=4&&interval<=65535);
 std::array<std::vector<uint8_t>,4> parts;
 std::vector<std::thread> threads;
 for(unsigned i=0;i<count;++i)threads.emplace_back([&,i]{
  const unsigned start=i*band,h=std::min(band,height-start);
  parts[i]=encodeStrip(y.subspan(size_t(start)*width,size_t(h)*width),
                      uv.subspan(size_t(start/2)*width,size_t((h+1)/2)*width),width,h,interval);
 });
 for(auto &thread:threads)thread.join();
 std::vector<uint8_t> output,firstHeader;
 for(unsigned i=0;i<count;++i) {
  const size_t begin=header(parts[i],height,interval);
  std::vector<uint8_t> current(parts[i].begin(),parts[i].begin()+begin);
  if(!i){firstHeader=current;output=current;}
  else {assert(current==firstHeader);output.push_back(0xff);output.push_back(0xd0+(i-1)%8);}
  output.insert(output.end(),parts[i].begin()+begin,parts[i].end()-2);
 }
 output.push_back(0xff);output.push_back(0xd9);return output;
}

std::vector<uint8_t> decode(const std::vector<uint8_t>&bytes,unsigned width,unsigned height,
                           const std::vector<uint8_t> *reference=nullptr) {
 jpeg_decompress_struct c{};jpeg_error_mgr error{};c.err=jpeg_std_error(&error);jpeg_create_decompress(&c);
 jpeg_mem_src(&c,bytes.data(),bytes.size());assert(jpeg_read_header(&c,TRUE)==JPEG_HEADER_OK);
 c.out_color_space=JCS_RGB;jpeg_start_decompress(&c);
 assert(c.output_width==width&&c.output_height==height&&c.output_components==3);
 std::vector<uint8_t> result(reference?width*3:size_t(width)*height*3);
 while(c.output_scanline<c.output_height) {
  const size_t offset=size_t(c.output_scanline)*width*3;
  JSAMPROW row=result.data()+(reference?0:offset);assert(jpeg_read_scanlines(&c,&row,1)==1);
  if(reference)assert(std::equal(row,row+width*3,reference->data()+offset));
 }
 jpeg_finish_decompress(&c);jpeg_destroy_decompress(&c);return result;
}

int main(int argc,char**) {
 const bool quick=argc>1;
 uint32_t random=1;
 for(auto dimensions:std::vector<std::pair<unsigned,unsigned>>{{16,16},{32,33},{1280,720},{4152,3119},{4152,3120}}) {
  const auto [width,height]=dimensions;
  for(int noise=0;noise<(quick?1:2);++noise) {
   std::vector<uint8_t> y(size_t(width)*height),uv(size_t(width)*((height+1)/2));
   for(unsigned row=0;row<height;++row)for(unsigned col=0;col<width;++col) {
    random=random*1664525+1013904223;y[size_t(row)*width+col]=noise?random>>24:16+(row/8+col/8)%220;
   }
   for(auto &v:uv){random=random*1664525+1013904223;v=noise?random>>24:112+((random>>24)&31);}
   for(int iteration=0;iteration<(quick?1:3);++iteration) {
    long long times[2]{};std::vector<uint8_t> bytes[2];
    for(int order=0;order<2;++order) {
     const int candidate=(iteration+order)%2;const auto start=std::chrono::steady_clock::now();
     bytes[candidate]=candidate?parallel(y,uv,width,height):encodeStrip(y,uv,width,height,0);
     times[candidate]=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
    }
    const auto pixels=decode(bytes[0],width,height);decode(bytes[1],width,height,&pixels);
    printf("size=%ux%u noise=%d iteration=%d old-us=%lld parallel-us=%lld old-bytes=%zu parallel-bytes=%zu decoded-pixels=identical\n",width,height,noise,iteration,times[0],times[1],bytes[0].size(),bytes[1].size());fflush(stdout);
   }
  }
 }
}
'''
cpp = perf/'bench-camera-jpeg-stripes.cpp'
cpp.write_text('#if defined(__ARM_NEON)\n#include <arm_neon.h>\n#endif\n'+fixture['header']+fixture['manager']+fixture['helpers']+fixture['methods']+tests)
base = Path('/home/debian/osprey-port')
includes = ['-DLIBCAMERA_BASE_PRIVATE', '-I'+str(base/'libcamera-osprey/include'), '-I'+str(base/'lineage/external/libjpeg-turbo'), '-I'+str(base/'lineage/external/libyuv/include')]
host = '/tmp/bench-camera-jpeg-stripes'
subprocess.run(['c++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror', '-fsanitize=address,undefined', *includes, str(cpp), '-ljpeg', '-lyuv', '-pthread', '-o', host], check=True)
subprocess.run([host, 'quick'], check=True)
compiler = base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(compiler), '-std=c++20', '-O2', '-mfpu=neon', *includes, str(cpp), '-static-libstdc++', '-L'+str(base/'lineage/out/target/product/osprey/system/vendor/lib'), '-ljpeg', '-lyuv', '-pthread', '-o', str(cpp.with_suffix(''))], check=True)
