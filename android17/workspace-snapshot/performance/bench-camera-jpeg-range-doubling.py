"""Build an exact-output ARM candidate; does not edit or deploy production code."""
from pathlib import Path
import runpy
import subprocess

perf = Path(__file__).resolve().parent
fixture = runpy.run_path(str(perf/'build-check-camera-jpeg-range-neon.py'))
helpers = fixture['helpers']
start = helpers.index('#ifdef __ARM_NEON', helpers.index('void expandJpegRow'))
end = helpers.index('#endif', start)
candidate = helpers[:start] + '''#ifdef __ARM_NEON
	const int16_t scale = chroma ? 18688 : 19072;
	const int16x8_t center = vdupq_n_s16(chroma ? 128 : 16);
	const int16x8_t offset = vdupq_n_s16(chroma ? 128 : 0);
	for (; x + 8 <= width; x += 8) {
		const int16x8_t samples = vreinterpretq_s16_u16(vmovl_u8(vld1_u8(source + x)));
		const int16x8_t centered = vshlq_n_s16(vsubq_s16(samples, center), 6);
		const int16x8_t scaled = vqdmulhq_n_s16(centered, scale);
		vst1_u8(destination + x, vqmovun_s16(vaddq_s16(vrshrq_n_s16(scaled, 5), offset)));
	}
''' + helpers[end:]
combined = helpers.replace('void expandJpegRow(', '__attribute__((noinline)) void expandJpegRowOld(')
combined += candidate[candidate.index('void expandJpegRow('):].replace('void expandJpegRow(', '__attribute__((noinline)) void expandJpegRow(')
code = fixture['code'].replace(helpers, combined)
code = code[:code.index('    const unsigned width=4152,height=3120;')] + r'''
    for(bool chroma:{false,true}) {
      const unsigned width=chroma?2076:4152,height=chroma?1560:3120;
      std::vector<uint8_t> src(width*height),old(src.size()),next(src.size());
      for(size_t x=0;x<src.size();++x)src[x]=uint8_t(x);
      for(int iteration=0;iteration<12;++iteration) {
        long long timing[2];
        for(int order=0;order<2;++order) {
          const int variant=(iteration+order)%2;
          auto fn=variant?expandJpegRow:expandJpegRowOld;
          auto &dst=variant?next:old;
          const auto start=std::chrono::steady_clock::now();
          for(unsigned row=0;row<height;++row)fn(src.data()+row*width,dst.data()+row*width,width,chroma);
          timing[variant]=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
        }
        assert(old==next);
        printf("chroma=%d iteration=%d old-us=%lld candidate-us=%lld\n",chroma,iteration,timing[0],timing[1]);
      }
    }
    puts("Exact scalar output, in-place, guard pages and alternating-order ARM benchmark passed");
}
'''
cpp = perf/'bench-camera-jpeg-range-doubling.cpp'
cpp.write_text(code)
(perf/'jpeg-range-doubling-candidate.inc').write_text(candidate)
compiler = '/home/debian/osprey-port/android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([compiler, '-std=c++20', '-O2', '-mfpu=neon', '-fno-vectorize', '-fno-slp-vectorize',
                '-Wall', '-Wextra', '-Werror', '-static-libstdc++', str(cpp), '-o', str(cpp.with_suffix(''))], check=True)
print('Candidate compiled; production source and installed runtime unchanged')
