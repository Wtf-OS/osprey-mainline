#include <algorithm>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <vector>
#include <cstdio>
#include <thread>
#include <libyuv.h>
static int colourToNv12(uint8_t *rgb, int rgbStride, uint8_t *y, int yStride,
			uint8_t *uv, int uvStride, int width, int height, bool colourBoost)
{
	if (!rgb || !y || !uv || width <= 0 || height <= 0)
		return -EINVAL;
	if (!colourBoost)
		return libyuv::ARGBToNV12(rgb, rgbStride, y, yStride, uv, uvStride, width, height);

	// shortcut: saturation is uncalibrated; replace after sensor CCM measurements.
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
int main() {
 unsigned cases=0;
 for(auto size:std::vector<std::pair<int,int>>{{2,2},{6,6},{18,10},{1272,720},{1280,720},{2552,1920},{4152,3120}})
 for(int count:{1,2,3,4,8}) for(int extra:{0,64}) for(bool boost:{false,true}) {
  int w=size.first,h=size.second,rs=w*4+extra,ns=(w+127)&~127;
  int lines=(h/count)&~1;
  std::vector<uint8_t> rgb(rs*h+64),ref,y(ns*h+64,16),yr=y,uv(ns*((h+1)/2)+64,128),ur=uv;
  unsigned random=123;for(auto &v:rgb){random=random*1664525+1013904223;v=random>>24;}ref=rgb;
  assert(colourToNv12(ref.data(),rs,yr.data(),ns,ur.data(),ns,w,h,boost)==0);
  if(lines==0) {
   assert(colourToNv12(rgb.data(),rs,y.data(),ns,uv.data(),ns,w,h,boost)==0);
  } else {
   std::vector<std::thread> workers;
   for(int index=0;index<count;index++) workers.emplace_back([&,index]{
    int start=index*lines,end=index==count-1?h:start+lines;
    assert(colourToNv12(rgb.data()+size_t(start)*rs,rs,y.data()+size_t(start)*ns,ns,
       uv.data()+size_t(start/2)*ns,ns,w,end-start,boost)==0);
   });
   for(auto &worker:workers)worker.join();
  }
  assert(rgb==ref && y==yr && uv==ur);cases++;
 }
 printf("Parallel conversion: %u complete RGB/Y/UV/padding/canary cases passed\n",cases);
}
