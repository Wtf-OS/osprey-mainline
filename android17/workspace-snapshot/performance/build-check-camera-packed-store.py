from pathlib import Path
import subprocess,sys
base=Path('/home/debian/osprey-port');perf=Path(__file__).resolve().parent
s=(base/'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
current=s
if '--production' in sys.argv:
 s=(perf/'debayer-before-packed-store.cpp').read_text()
oldmacros=s[s.index('#define GAMMA('):s.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer8_')]
a=oldmacros.index('#define STORE_PIXEL(');b=oldmacros.index('\n/*',a)
newstore=r'''#define STORE_PIXEL(b_, g_, r_) \
    if constexpr (ccmEnabled) { \
        const CcmColumn &blue = blueCcm_[b_]; \
        const CcmColumn &green = greenCcm_[g_]; \
        const CcmColumn &red = redCcm_[r_]; \
        GAMMA(blue.b + green.b + red.b); \
        GAMMA(blue.g + green.g + red.g); \
        GAMMA(blue.r + green.r + red.r); \
        if constexpr (addAlphaByte) \
            *dst++ = 255; \
    } else { \
        const uint8_t pixel[] = { blue_[b_], green_[g_], red_[r_], 255 }; \
        std::memcpy(dst, pixel, addAlphaByte ? 4 : 3); \
        dst += addAlphaByte ? 4 : 3; \
    } \
    x++;
'''
newmacros=oldmacros[:a]+newstore+oldmacros[b:]
if '--production' in sys.argv:
 actual=current[current.index('#define GAMMA('):current.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer8_')]
 assert actual==newmacros
 newmacros=actual
(perf/'camera-packed-store-macro.txt').write_text(newstore)
fixture=(perf/'check-camera-raw10-neon.cpp').read_text()
head=fixture[:fixture.index('#define GAMMA(')].replace('#include <arm_neon.h>','#include <cstring>')
tests=fixture[fixture.index('template<bool alpha,bool ccm> void compare('):]
tests=tests.replace('NEON','packed store').replace('neon','packed')
tests=tests.replace('debayer10P_GRGR_BGR888<true,true>(dst.data(),src)', 'debayer10P_GRGR_BGR888<true,false>(dst.data(),src)')
code=head
for cls,macros in [('Old',oldmacros),('New',newmacros)]:
 code+=macros
 for name in ['BGBG','GRGR','GBGB','RGRG']:
  a=s.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer10P_'+name);opening=s.index('{',a);depth=1;b=opening+1
  while depth:depth+=(s[b]=='{')-(s[b]=='}');b+=1
  assert s[a:b] in current
  code+=s[a:b].replace('DebayerCpu::',cls+'::')+'\n'
 code+='\n#undef GAMMA\n#undef STORE_PIXEL\n#undef BGGR_BGR888\n#undef GRBG_BGR888\n#undef GBRG_BGR888\n#undef RGGB_BGR888\n'
code+=tests
p=perf/'check-camera-packed-store.cpp';p.write_text(code)
compiler=base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(compiler),'-std=c++20','-O3','-mfpu=neon','-Wall','-Wextra','-Werror','-static-libstdc++',str(p),'-o',str(perf/'check-camera-packed-store')],check=True)
subprocess.run(['/usr/bin/c++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(p),'-o','/tmp/check-camera-packed-store'],check=True)
subprocess.run(['/tmp/check-camera-packed-store'],check=True)
