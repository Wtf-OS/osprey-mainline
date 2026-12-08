from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');root=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');p=root/'src/libcamera/software_isp/debayer_cpu.cpp'
helper='''static int colourToNv12(uint8_t *rgb, int rgbStride, uint8_t *y, int yStride,
			uint8_t *uv, int uvStride, int width, int height, bool colourBoost)
{
	if (!rgb || !y || !uv || width <= 0 || height <= 0)
		return -EINVAL;
	if (!colourBoost)
		return libyuv::ARGBToNV12(rgb, rgbStride, y, yStride, uv, uvStride, width, height);

	static constexpr int8_t matrix[] = {
		74, -7, -3, 0, -1, 69, -4, 0,
		-1, -7, 72, 0, 0, 0, 0, 64,
	};
	// Keep corrected RGB rows hot instead of rereading a full intermediate image.
	for (int row = 0; row < height; row += 2) {
		uint8_t *source = rgb + size_t(row) * rgbStride;
		const int rows = std::min(2, height - row);
		int ret = libyuv::ARGBColorMatrix(source, rgbStride, source, rgbStride,
						matrix, width, rows);
		if (ret)
			return ret;
		ret = libyuv::ARGBToNV12(source, rgbStride, y + size_t(row) * yStride, yStride,
					uv + size_t(row / 2) * uvStride, uvStride, width, rows);
		if (ret)
			return ret;
	}
	return 0;
}

'''
def change(s):
 start=s.index('\tif (nv12Output_ && colourBoost_) {',s.index('void DebayerCpu::process('));end=s.index('\n\tif (nv12Output_) {',start)
 # The diagnostic phase marker at this boundary must remain for temporary profiling.
 chunk=s[start:end]; marker='\tphase[2] = std::chrono::steady_clock::now();\n' if 'phase[2]' in chunk else ''
 s=s[:start]+marker+s[end:]
 old='''int ret = libyuv::ARGBToNV12(rgbBuffer_.data(), outputConfig_.stride,
						  y, nv12Stride_, uv, nv12Stride_,
						  window_.width, window_.height);'''
 assert s.count(old)==1
 s=s.replace(old,'''int ret = colourToNv12(rgbBuffer_.data(), outputConfig_.stride,
						 y, nv12Stride_, uv, nv12Stride_,
						 window_.width, window_.height, colourBoost_);''')
 s=s.replace('static void smoothLumaRow(',helper+'static void smoothLumaRow(',1)
 return s
p.write_text(change(p.read_text()))
(perf/'debayer-colour-fused-production.cpp').write_text(change((perf/'debayer-before-phase-profile.cpp').read_text()))
code=r'''
#include <algorithm>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <vector>
#include <cstdio>
#include <libyuv.h>
'''+helper+r'''
int main(){
 const int8_t matrix[]={74,-7,-3,0,-1,69,-4,0,-1,-7,72,0,0,0,0,64};
 for(auto size:std::vector<std::pair<int,int>>{{2,2},{6,5},{18,10},{1272,720},{1280,720},{2552,19},{4152,7}})
 for(int extra:{0,64}) for(bool boost:{false,true}) {
  int w=size.first,h=size.second,rs=w*4+extra,ns=(w+127)&~127;
  std::vector<uint8_t> rgb(rs*h+64),ref(rgb.size()),y(ns*h+64,16),yr=y,uv(ns*((h+1)/2)+64,128),ur=uv;
  unsigned random=123;for(auto &v:rgb){random=random*1664525+1013904223;v=random>>24;}ref=rgb;
  if(boost)assert(libyuv::ARGBColorMatrix(ref.data(),rs,ref.data(),rs,matrix,w,h)==0);
  assert(libyuv::ARGBToNV12(ref.data(),rs,yr.data(),ns,ur.data(),ns,w,h)==0);
  assert(colourToNv12(rgb.data(),rs,y.data(),ns,uv.data(),ns,w,h,boost)==0);
  assert(rgb==ref && y==yr && uv==ur);
 }
 uint8_t pixel[8]{};assert(colourToNv12(nullptr,4,pixel,2,pixel,2,2,2,true)==-EINVAL);
 assert(colourToNv12(pixel,4,pixel,2,pixel,2,0,2,true)==-EINVAL);
 puts("Fused production colour/NV12: 28 exact RGB/Y/UV/padding/canary cases and invalid inputs passed");
}
''';cpp=perf/'check-camera-colour-fused.cpp';cpp.write_text(code)
subprocess.run(['/usr/bin/c++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(cpp),'-lyuv','-o','/tmp/check-camera-colour-fused'],check=True)
subprocess.run(['/tmp/check-camera-colour-fused'],check=True)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
