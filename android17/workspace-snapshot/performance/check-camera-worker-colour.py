from pathlib import Path
import sys

perf = Path(__file__).resolve().parent
source = Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
a = source.index('\tint ret = 0;\n\tif (debayer_->nv12Output_')
b = source.index('\n\tdebayer_->workPendingMutex_.lock();', a)
block = source[a:b]
finish_start = source.index('\n\tif (ret)\n\t\tdebayer_->conversionResult_ = ret;', b)
finish_end = source.index('\n\tdebayer_->workPendingMutex_.unlock();', finish_start)
finish = source[finish_start:finish_end]
assert source.index('debayer_->conversionResult_ = ret;', b) > b
assert 'conversionResult = conversionResult_;' in source
assert 'int ret = conversionResult;' in source
wrapper = r'''
struct TestDebayer {
 bool nv12Output_=true,colourBoost_;
 int conversionResult_=0;
 unsigned workPending_=0;
 int nv12Stride_;
 struct {int stride;} outputConfig_;
 struct {int width,height;} window_;
 std::vector<uint8_t> nv12Buffer_;
};
static int band(TestDebayer *debayer_,uint8_t *dst,unsigned yStart_,unsigned yEnd_) {
 auto &window=debayer_->window_;
''' + block + r'''
 return ret;
}
static void finish(TestDebayer *debayer_,int ret,unsigned threadIndex_) {
''' + finish + r'''
}
static void checkCompletion() {
 TestDebayer d;d.colourBoost_=true;d.nv12Stride_=16;d.outputConfig_.stride=32;d.window_={8,2};
 d.nv12Buffer_.resize(48);
 assert(band(&d,nullptr,0,2)==-EINVAL);
 assert(band(&d,nullptr,0,0)==0);
 d.nv12Output_=false;assert(band(&d,nullptr,0,2)==0);
 for(bool failFirst:{false,true}) {
  d.workPending_=3;d.conversionResult_=0;
  finish(&d,failFirst?-EINVAL:0,0);
  finish(&d,failFirst?0:-EINVAL,1);
  assert(d.workPending_==0&&d.conversionResult_==-EINVAL);
 }
 d.workPending_=1;d.conversionResult_=0;finish(&d,0,0);
 assert(d.workPending_==0&&d.conversionResult_==0);
}
static unsigned threadCount=1,patternHeight=2;
static int colourNew(uint8_t *rgb,int rs,uint8_t *y,int ys,uint8_t *uv,int us,int w,int h,bool boost) {
 if(!rgb||!y||!uv||w<=0||h<=0) return colourWhole(rgb,rs,y,ys,uv,us,w,h,boost);
 const int stride=std::max(ys,us);
 TestDebayer d;d.colourBoost_=boost;d.nv12Stride_=stride;d.outputConfig_.stride=rs;d.window_={w,h};
 d.nv12Buffer_.resize(size_t(stride)*(h+(h+1)/2));
 for(int row=0;row<h;row++)memcpy(d.nv12Buffer_.data()+size_t(row)*stride,y+size_t(row)*ys,ys);
 for(int row=0;row<(h+1)/2;row++)memcpy(d.nv12Buffer_.data()+size_t(h+row)*stride,uv+size_t(row)*us,us);
 const unsigned lines=(h/threadCount)&~(patternHeight-1);
 std::vector<int> results(threadCount,0);std::vector<std::thread> workers;
 for(unsigned i=0;i<threadCount;i++) {
  unsigned first=i*lines,last=i+1==threadCount?h:first+lines;
  workers.emplace_back([&,i,first,last]{results[i]=band(&d,rgb+size_t(first)*rs,first,last);});
 }
 for(auto &t:workers)t.join();
 for(int row=0;row<h;row++)memcpy(y+size_t(row)*ys,d.nv12Buffer_.data()+size_t(row)*stride,ys);
 for(int row=0;row<(h+1)/2;row++)memcpy(uv+size_t(row)*us,d.nv12Buffer_.data()+size_t(h+row)*stride,us);
 for(int ret:results)if(ret)return ret;
 return 0;
}
'''
script = (perf / 'build-check-camera-colour-nv12-fused.py').read_text()
script = script.replace('#include <vector>', '#include <vector>\n#include <thread>')
script = script.replace("'colourNew(',1)", "'colourWhole(',1)")
script = script.replace("wrapper=method+wrapper[wrapper.index('\\nstruct Guarded'):]", "wrapper=method+wrapper+original_wrapper[original_wrapper.index('\\nstruct Guarded'):]")
# Save the existing cases before installing the actual worker-band wrapper.
script = script.replace("helper=(perf/'camera-colour-nv12-fused.inc').read_text()", "original_wrapper=wrapper\nwrapper=worker_wrapper\nhelper=(perf/'camera-colour-nv12-fused.inc').read_text()")
script = script.replace("p=perf/'check-camera-colour-nv12-fused.cpp'", "wrapper=wrapper.replace('unsigned cases=0;', 'unsigned cases=0; for(threadCount=1;threadCount<=8;threadCount++) for(patternHeight: {2u,4u}) {').replace('for(patternHeight: {2u,4u})', 'for(unsigned pattern: {2u,4u})').replace('for(unsigned pattern: {2u,4u}) {', 'for(unsigned pattern: {2u,4u}) { patternHeight=pattern;').replace(' assert(colourNew(nullptr', ' } assert(colourNew(nullptr')\nwrapper=wrapper[:wrapper.index(' const int w=1280,h=720')]+'}\\n'\np=perf/'check-camera-worker-colour.cpp'")
script = script.replace("perf/'check-camera-colour-nv12-fused'", "perf/'check-camera-worker-colour'")
script = script.replace("p.write_text(head+old+helper+wrapper)", "p.write_text(head+old+helper+wrapper.replace('unsigned cases=0;', 'checkCompletion(); unsigned cases=0;'))")
# The worker calls the unchanged production colourToNv12 function.
wrapper = wrapper.replace('colourToNv12(dst,', 'colourWhole(dst,')
worker_wrapper = wrapper
sys.argv = [__file__, '--production']
exec(compile(script, str(perf / 'build-check-camera-colour-nv12-fused.py'), 'exec'))
