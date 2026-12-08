"""Compare prepacked colour lookup tables without modifying production code."""
from pathlib import Path
import subprocess

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
source = (base / 'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
fixture = (perf / 'check-camera-raw10-neon.cpp').read_text()
header = fixture[:fixture.index('#define GAMMA(')].replace('#include <arm_neon.h>\n', '')
header = header.replace('struct Tables {', 'struct Tables {\n std::array<uint32_t,256> redPacked_,greenPacked_,bluePacked_;')
header = '#include <cstring>\n#include <bit>\nstatic_assert(std::endian::native == std::endian::little);\n' + header
macros = source[source.index('#define GAMMA('):source.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer8_')]
store_start = macros.index('#define STORE_PIXEL(')
store_end = macros.index('/*', store_start)
original_store = macros[store_start:store_end]
candidate_store = original_store.replace(
    '\tif constexpr (ccmEnabled) {',
    '\tif constexpr (!ccmEnabled && addAlphaByte) { \\\n\t\tconst uint32_t packed = bluePacked_[b_] | greenPacked_[g_] | redPacked_[r_]; \\\n\t\tstd::memcpy(dst, &packed, 4); dst += 4; \\\n\t} else if constexpr (ccmEnabled) {',
    1,
).replace('\tif constexpr (addAlphaByte)', '\tif constexpr (addAlphaByte && ccmEnabled)')
# The no-CCM RGB24 branch still uses the original three byte stores.
assert candidate_store != original_store
code = header + macros
for owner in ('Old', 'New'):
    if owner == 'New':
        code += '\n#undef STORE_PIXEL\n' + candidate_store
    for pattern in ('BGBG', 'GRGR', 'GBGB', 'RGRG'):
        start = source.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer10P_' + pattern)
        end = source.index('\n}\n', start) + 2
        code += source[start:end].replace('void DebayerCpu::', '__attribute__((noinline)) void ' + owner + '::') + '\n'

tests = (perf / 'check-camera-raw10-restrict.cpp').read_text()
tests = tests[tests.index('template<bool alpha,bool ccm> void compare('):]
marker = ' size_t page=sysconf(_SC_PAGESIZE);'
assert tests.count(marker) == 1
tests = tests.replace(marker, '''
 for(unsigned i=0;i<256;++i) {
  next.bluePacked_[i]=uint32_t(next.blue_[i]) | 0xff000000U;
  next.greenPacked_[i]=uint32_t(next.green_[i])<<8;
  next.redPacked_[i]=uint32_t(next.red_[i])<<16;
 }
''' + marker)
tests = tests.replace('scalar/restrict', 'scalar/prepacked-LUT')
cpp = perf / 'check-camera-packed-lut.cpp'
cpp.write_text(code + tests)
host = base / 'check-camera-packed-lut-host'
subprocess.run(['c++', '-std=c++20', '-O1', '-Wall', '-Wextra', '-Werror', '-fsanitize=address,undefined', str(cpp), '-o', str(host)], check=True)
subprocess.run([str(host)], check=True)
compiler = base / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi35-clang++'
subprocess.run([str(compiler), '-std=c++20', '-O3', '-mfpu=neon', '-mcpu=cortex-a53', '-Wall', '-Wextra', '-Werror', '-static-libstdc++', str(cpp), '-o', str(perf / 'check-camera-packed-lut-arm')], check=True)
