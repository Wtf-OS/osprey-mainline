"""Compare actual old/new worker loops, RAW10 rows and colour conversion."""
from pathlib import Path
import subprocess
import sys

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
current = (base/'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
previous = (perf/'rgb-tiles-before-debayer_cpu.cpp').read_text()
tail = '    const int noiseMode ='
assert previous[previous.index(tail):].replace('rgbBuffer_', 'lumaBuffer_') == current[current.index(tail):]
assert 'nv12Output_ ? nullptr : out.planes()[0].data()' in current

def method(text, name):
    start = text.index(name)
    end = text.index('\n}\n', start) + 2
    return text[start:end] + '\n'

head = r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <mutex>
#include <condition_variable>
#include <thread>
#include <vector>
#include <libyuv/convert_from_argb.h>
#include <libyuv/planar_functions.h>
#if defined(__ARM_NEON)
#include <arm_neon.h>
#endif
struct Rectangle { unsigned width,height; int x,y; };
static bool injectError=false;
'''
helper = current[current.index('// shortcut: saturation is uncalibrated;'):current.index('\nstatic void smoothLumaRow')]
helper = helper.replace('static int colourToNv12(', 'static int colourActual(')
head += helper + r'''
static int colourToNv12(uint8_t *r,int rs,uint8_t *y,int ys,uint8_t *uv,int us,int w,int h,bool boost) {
 return injectError?-EIO:colourActual(r,rs,y,ys,uv,us,w,h,boost);
}
struct Result { std::vector<uint8_t> output; std::vector<uint64_t> stats; int error; size_t rgbBytes; };
'''
decl = r'''
struct Debayer { struct DebayerInputConfig { unsigned stride,bpp; struct {unsigned width,height;} patternSize; }; };
struct Stats {
 unsigned height,bytes,pattern; std::vector<uint64_t> data;
 Stats(unsigned h,unsigned n,unsigned p):height(h),bytes(n),pattern(p),data(h*8*2){}
 void record(unsigned y,const uint8_t *src[],unsigned thread,unsigned which) {
  assert(y<height&&thread<8);uint64_t value=123;
  for(unsigned r=0;r<=pattern;r++)for(unsigned x=0;x<bytes;x++)value=(value^src[r][x])*1099511628211ULL;
  data[(thread*height+y)*2+which]=value;
 }
 void processLine0(uint32_t,unsigned y,const uint8_t *src[],unsigned t){record(y,src,t,0);}
 void processLine2(uint32_t,unsigned y,const uint8_t *src[],unsigned t){record(y,src,t,1);}
};
struct DebayerCpu {
 struct CcmColumn{int16_t r,g,b;};
 std::array<CcmColumn,256> redCcm_,greenCcm_,blueCcm_;
 std::array<uint8_t,256> red_,green_,blue_,gammaLut_;
 Rectangle window_;
 Debayer::DebayerInputConfig inputConfig_;
 struct {unsigned stride;} outputConfig_;
 bool nv12Output_,colourBoost_,ccm_,alpha_;
 unsigned nv12Stride_,rowPattern_,workPending_;
 int conversionResult_=0;
 std::mutex workPendingMutex_; std::condition_variable workPendingCv_;
 std::vector<uint8_t> nv12Buffer_;
 std::unique_ptr<Stats> stats_;
 DebayerCpu() {
  for(unsigned i=0;i<256;i++) {
   redCcm_[i]={int16_t(i*3),int16_t(-int(i)/5),int16_t(i/7)};
   greenCcm_[i]={int16_t(-int(i)/4),int16_t(i*2),int16_t(-int(i)/6)};
   blueCcm_[i]={int16_t(i/9),int16_t(-int(i)/8),int16_t(i*2)};
   red_[i]=uint8_t(i*3);green_[i]=uint8_t(i*5);blue_[i]=uint8_t(i*7);gammaLut_[i]=uint8_t(i*17);
  }
 }
'''
names = ['BGBG', 'GRGR', 'GBGB', 'RGRG']
for name in names:
    decl += f'template<bool addAlphaByte,bool ccmEnabled> void debayer10P_{name}_BGR888(uint8_t*,const uint8_t*[]);\n'
decl += r'''
 template<bool a,bool c> void row(unsigned pattern,uint8_t *dst,const uint8_t *src[]) {
  switch(pattern) {
   case 0:debayer10P_BGBG_BGR888<a,c>(dst,src);break;
   case 1:debayer10P_GRGR_BGR888<a,c>(dst,src);break;
   case 2:debayer10P_GBGB_BGR888<a,c>(dst,src);break;
   case 3:debayer10P_RGRG_BGR888<a,c>(dst,src);break;
  }
 }
 void dispatch(unsigned line,uint8_t *dst,const uint8_t *src[]) {
  unsigned pattern=rowPattern_^ (line&1);
  if(alpha_){if(ccm_)row<true,true>(pattern,dst,src);else row<true,false>(pattern,dst,src);}
  else {if(ccm_)row<false,true>(pattern,dst,src);else row<false,false>(pattern,dst,src);}
 }
 void debayer0(uint8_t*d,const uint8_t*s[]){dispatch(0,d,s);}
 void debayer1(uint8_t*d,const uint8_t*s[]){dispatch(1,d,s);}
 void debayer2(uint8_t*d,const uint8_t*s[]){dispatch(2,d,s);}
 void debayer3(uint8_t*d,const uint8_t*s[]){dispatch(3,d,s);}
};
struct DebayerCpuThread {
 DebayerCpu *debayer_;unsigned threadIndex_,yStart_,yEnd_,lineBufferLength_,lineBufferPadding_,lineBufferIndex_;
 static constexpr unsigned kMaxLineBuffers=5;
 std::vector<uint8_t> lineBuffers_[kMaxLineBuffers],rgbRows_;
 bool enableInputMemcpy_;
 DebayerCpuThread(DebayerCpu*d,unsigned i,bool copy):debayer_(d),threadIndex_(i),enableInputMemcpy_(copy){}
 void configure(unsigned,unsigned);
 void setupInputMemcpy(const uint8_t *[]);
 void shiftLinePointers(const uint8_t *[],const uint8_t *);
 void memcpyNextLine(const uint8_t *[]);
 void process(uint32_t,const uint8_t*,uint8_t*);
 RETURN process2(uint32_t,const uint8_t*,uint8_t*);
 RETURN process4(uint32_t,const uint8_t*,uint8_t*);
 EXTRA
};
'''
run = r'''
static Result run(unsigned width,unsigned height,unsigned count,unsigned patternHeight,unsigned top,
                  bool copy,unsigned mosaic,bool ccm,bool nv,bool alpha,bool boost) {
 DebayerCpu d;d.window_={width,height,4,int(top)};
 unsigned inStride=((width+8)*5/4+63)&~63u;
 d.inputConfig_={inStride,10,{4,patternHeight}};
 d.outputConfig_.stride=width*(alpha?4:3);d.nv12Output_=nv;d.nv12Stride_=(width+127)&~127u;
 d.colourBoost_=boost;d.ccm_=ccm;d.alpha_=alpha;d.rowPattern_=mosaic;
 d.stats_=std::make_unique<Stats>(height,width*5/4,patternHeight);
 std::vector<uint8_t> input(size_t(inStride)*(height+top+patternHeight));
 unsigned seed=123;for(auto &v:input){seed=seed*1664525+1013904223;v=seed>>24;}
 d.nv12Buffer_.resize(size_t(d.nv12Stride_)*(height+(height+1)/2),0xa5);
 std::vector<uint8_t> rgb(nv?RGB_SIZE:0);
 std::vector<uint8_t> output(nv?0:size_t(d.outputConfig_.stride)*height,0x73);
 std::vector<std::unique_ptr<DebayerCpuThread>> workers;
 unsigned lines=(height/count)&~(patternHeight-1),first=0;
 d.workPending_=(1u<<count)-1;
 for(unsigned i=0;i<count;i++) {
  auto t=std::make_unique<DebayerCpuThread>(&d,i,copy);
  unsigned last=i+1==count?height:first+lines;t->configure(first,last);first=last;
  workers.push_back(std::move(t));
 }
 std::vector<std::thread> threads;
 for(auto &t:workers)threads.emplace_back([&,ptr=t.get()]{ptr->process(7,input.data(),nv?rgb.data():output.data());});
 for(auto &t:threads)t.join();
 assert(d.workPending_==0);
 size_t rgbBytes=rgb.size();for(auto &t:workers)rgbBytes+=t->rgbRows_.size();
 return {nv?std::move(d.nv12Buffer_):std::move(output),std::move(d.stats_->data),d.conversionResult_,rgbBytes};
}
'''
code = head
for label, text in [('Control', previous), ('Tiled', current)]:
    code += '\nnamespace ' + label + ' {\n' + decl.replace('RETURN', 'int' if label=='Tiled' else 'void').replace('EXTRA', 'int convertRows(unsigned,unsigned);' if label=='Tiled' else '')
    code += text[text.index('#define GAMMA('):text.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer8_')]
    for name in names:
        code += method(text, 'template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer10P_' + name)
    for name in ['configure', 'setupInputMemcpy', 'shiftLinePointers', 'memcpyNextLine', 'process', 'process2', 'process4']:
        code += method(text, ('int' if label=='Tiled' and name in ['process2','process4'] else 'void') + ' DebayerCpuThread::' + name + '(')
    if label=='Tiled':
        code += method(text, 'int DebayerCpuThread::convertRows(')
    code += run.replace('RGB_SIZE', '0' if label=='Tiled' else 'size_t(d.outputConfig_.stride)*height') + '\n}\n'
alloc_start = current.index('\t\tconst size_t lumaSize =')
alloc_end = current.index('\n\t\tnv12Buffer_.resize', alloc_start)
allocation = current[alloc_start:alloc_end]
code += r'''
static size_t scratchSize(unsigned w,unsigned h,unsigned pitch,bool enabled) {
 struct {struct {unsigned width,height;} size;} outputCfg{{w,h}};
 struct {unsigned stride;} outputConfig_{w*4};
 unsigned nv12Stride_=pitch;bool lumaDenoise_=enabled;
 struct {size_t size=0;void resize(size_t n){size=n;}} lumaBuffer_;
''' + allocation + r'''
 return lumaBuffer_.size;
}
static void checkAllocation() {
 for(unsigned w:{4u,8u,28u,64u,1272u,1280u,2552u,4152u})for(unsigned h:{2u,8u,12u,3120u}) {
  const size_t old=size_t(w)*4*h,pitch=(w+127)&~127u;
  const size_t needed=pitch*h+size_t((w+1)/2)*((h+1)/2);
  const size_t next=scratchSize(w,h,pitch,true);
  assert(next<=old&&next==std::min(old,needed));
  assert((old>=needed)==(next>=needed));
  assert(scratchSize(w,h,pitch,false)==0);
 }
}
'''
code += r'''
static unsigned cases=0;
static void check(unsigned w,unsigned h,unsigned threads,unsigned pattern,unsigned top,bool copy,unsigned mosaic,bool ccm,bool nv,bool alpha,bool boost) {
 auto a=Control::run(w,h,threads,pattern,top,copy,mosaic,ccm,nv,alpha,boost);
 auto b=Tiled::run(w,h,threads,pattern,top,copy,mosaic,ccm,nv,alpha,boost);
 assert(a.error==b.error);
 assert(a.output==b.output);
 if(!injectError)assert(a.stats==b.stats);
 if(nv)assert(b.rgbBytes<=size_t(w)*4*pattern*threads);
 cases++;
}
int main(){
 checkAllocation();
 for(unsigned ph:{2u,4u})for(unsigned top:{0u,2u})for(unsigned h:{2u,8u,12u}) {
  if(h%ph||(ph==4&&top==0))continue;
  for(unsigned w:{4u,8u,28u,64u,1272u,4152u})for(unsigned threads:{1u,4u,8u})for(bool copy:{false,true})
   for(unsigned mosaic:{0u,1u,2u,3u})for(bool ccm:{false,true})for(bool boost:{false,true})
    check(w,h,threads,ph,top,copy,mosaic,ccm,true,true,boost);
 }
 for(bool copy:{false,true})for(unsigned ph:{2u,4u})for(bool alpha:{false,true})
  check(64,16,4,ph,2,copy,2,true,false,alpha,true);
 for(unsigned ph:{2u,4u})check(8,3120,8,ph,2,true,1,false,true,true,false);
 injectError=true;
 for(unsigned ph:{2u,4u})check(64,16,8,ph,2,true,1,true,true,true,true);
 printf("%u old/new worker, RAW10 mosaic, CCM, copy, statistics, edge, UV, RGB output and error cases passed\n",cases);
}
'''
cpp = perf/'check-camera-rgb-tiles.cpp'
cpp.write_text(code)
binary = perf/('check-camera-rgb-tiles-arm' if '--android' in sys.argv else 'check-camera-rgb-tiles-host')
args = ['-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-pthread']
if '--android' in sys.argv:
    compiler = base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi35-clang++'
    args += ['-static-libstdc++','-I'+str(base/'lineage/external/libyuv/include'),'-L'+str(base/'lineage/out/target/product/osprey/system/lib')]
else:
    compiler = Path('/usr/bin/c++')
    args += ['-fsanitize=address,undefined']
subprocess.run([str(compiler),*args,str(cpp),'-lyuv','-o',str(binary)],check=True)
if '--android' not in sys.argv:
    subprocess.run([str(binary)],check=True)
