"""Benchmark disjoint RAW/RGB pointers without editing the production source."""
from pathlib import Path
import subprocess

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
source = (base/'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
checkpoint = perf/'raw10-restrict-before-debayer_cpu.cpp'
control = checkpoint.read_text() if checkpoint.exists() else source
fixture = (perf/'check-camera-raw10-neon.cpp').read_text()
code = fixture[:fixture.index('#define GAMMA(')].replace('#include <arm_neon.h>\n', '')
code += source[source.index('#define GAMMA('):source.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer8_')]
for owner in ['Old', 'New']:
    text = control if owner == 'Old' else source
    for pattern in ['BGBG', 'GRGR', 'GBGB', 'RGRG']:
        a = text.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer10P_' + pattern)
        b = text.index('\n}\n', a) + 2
        body = text[a:b].replace('void DebayerCpu::', '__attribute__((noinline)) void ' + owner + '::')
        if owner == 'New':
            assert body.count('uint8_t *dst,') + body.count('uint8_t *__restrict dst,') == 1
            body = body.replace('uint8_t *dst,', 'uint8_t *__restrict dst,')
        code += body + '\n'
a = fixture.index('template<bool alpha,bool ccm> void compare(')
b = fixture.index(' old.window_.width=next.window_.width=1280;', a)
code += fixture[a:b] + r'''
 old.window_.width=next.window_.width=1280;
 std::array<std::vector<uint8_t>,3> rows;const uint8_t *src[3];
 for(unsigned r=0;r<3;r++){rows[r].resize(1280*5/4+3);for(auto &v:rows[r]){seed=seed*1664525+1013904223;v=seed>>24;}src[r]=rows[r].data()+2;}
 std::vector<uint8_t>a(1280*4),b(a.size());
 for(bool ccm:{false,true}) {
  std::array<long long,12> ot,nt;
  for(unsigned trial=0;trial<ot.size();trial++) {
   auto timed=[&](auto &obj,auto &dst){
    auto t=std::chrono::steady_clock::now();
    for(unsigned row=0;row<720;row++) {
     if(ccm) {
      if(row&1)obj.template debayer10P_GRGR_BGR888<true,true>(dst.data(),src);
      else obj.template debayer10P_BGBG_BGR888<true,true>(dst.data(),src);
     } else {
      if(row&1)obj.template debayer10P_GRGR_BGR888<true,false>(dst.data(),src);
      else obj.template debayer10P_BGBG_BGR888<true,false>(dst.data(),src);
     }
    }
    return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-t).count();
   };
   if(trial%2){nt[trial]=timed(next,b);ot[trial]=timed(old,a);}
   else{ot[trial]=timed(old,a);nt[trial]=timed(next,b);}
   assert(a==b);
  }
  std::sort(ot.begin(),ot.end());std::sort(nt.begin(),nt.end());
  printf("CCM=%d cached720p scalar/restrict median_us=%lld/%lld\n",ccm,(ot[5]+ot[6])/2,(nt[5]+nt[6])/2);
 }
 puts("RAW10 four-pattern/CCM/alpha/tail/guard-page exact-byte checks passed");
}
'''
cpp = perf/'check-camera-raw10-restrict.cpp'
cpp.write_text(code)
subprocess.run(['c++','-std=c++20','-O1','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(cpp),'-o','/tmp/check-camera-raw10-restrict'],check=True)
subprocess.run(['/tmp/check-camera-raw10-restrict'],check=True)
compiler = base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi35-clang++'
subprocess.run([str(compiler),'-std=c++20','-O3','-mfpu=neon','-mcpu=cortex-a53','-Wall','-Wextra','-Werror','-static-libstdc++',str(cpp),'-o',str(perf/'check-camera-raw10-restrict-arm')],check=True)
