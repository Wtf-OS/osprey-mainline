from pathlib import Path
import subprocess
import sys

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
source = (base / 'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
start = source.index('static uint8x8x4_t correctColour8(')
end = source.index('\nstatic uint8x8_t colourLuma8', start)
original = source[start:end]
candidate = original[:original.index('    p.val[0] =')] + '''    const int16x8_t bg = vsubq_s16(b, g);
    const int16x8_t rg = vsubq_s16(r, g);
    p.val[0] = vqshrun_n_s16(vmlsq_n_s16(vmlaq_n_s16(vshlq_n_s16(b, 6), bg, 10), rg, 3), 6);
    p.val[1] = vqshrun_n_s16(vsubq_s16(vsubq_s16(vshlq_n_s16(g, 6), bg), vshlq_n_s16(rg, 2)), 6);
    p.val[2] = vqshrun_n_s16(vaddq_s16(vsubq_s16(vshlq_n_s16(r, 6), bg), vshlq_n_s16(rg, 3)), 6);
    return p;
}
'''
assert original != candidate
# Keep the algebra tied to the matrix it replaces.
assert '74, -7, -3, 0, -1, 69, -4, 0,' in source
assert '-1, -7, 72, 0, 0, 0, 0, 64,' in source
(perf / 'camera-colour-differences.inc').write_text(candidate)
control = original.replace('correctColour8(', 'correctColour8Control(')
a = source.index('static int colourToNv12Fused(')
b = source.index('\n#endif', a)
control += source[a:b].replace('colourToNv12Fused(', 'colourToNv12FusedControl(').replace('correctColour8(', 'correctColour8Control(')
control += '''
static int colourControl(uint8_t *rgb,int rs,uint8_t *y,int ys,uint8_t *uv,int us,int w,int h,bool boost) {
 if(boost&&rgb&&y&&uv&&w>0&&h>0&&rs/4>=w&&ys>=w&&us>=w&&!(w&7))
  return colourToNv12FusedControl(rgb,rs,y,ys,uv,us,w,h);
 return colourOld(rgb,rs,y,ys,uv,us,w,h,boost);
}
'''
# Reuse the guarded production-vs-libyuv check; benchmark current fused code.
script = (perf / 'build-check-camera-colour-nv12-fused.py').read_text()
script = script.replace("current[a:b]\n", "current[a:b].replace(original, candidate)\n")
script = script.replace("p=perf/'check-camera-colour-nv12-fused.cpp'", "wrapper = wrapper.replace('int main(){', control + '\\nint main(){').replace('next?colourNew:colourOld', 'next?colourNew:colourControl')\np=perf/'check-camera-colour-differences.cpp'")
script = script.replace("perf/'check-camera-colour-nv12-fused'", "perf/'check-camera-colour-differences'")
# Match production flags, not the previous fixture's Cortex-A53 instruction set.
script = script.replace("'-mcpu=cortex-a53',", "'-mtune=cortex-a53'," if '--tune' in sys.argv else '')
if '--tune' in sys.argv:
    script = script.replace("perf/'check-camera-colour-differences'", "perf/'check-camera-colour-differences-tuned'")
script = script.replace('720p colour+NV12 old/fused', '720p colour+NV12 fused/differences')
sys.argv = [__file__, '--production']
exec(compile(script, str(perf / 'build-check-camera-colour-nv12-fused.py'), 'exec'))
