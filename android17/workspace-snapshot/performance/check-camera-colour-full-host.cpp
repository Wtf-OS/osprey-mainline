
#include <algorithm>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <vector>
#include <cstdio>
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


int main(){
 const int8_t matrix[]={74,-7,-3,0,-1,69,-4,0,-1,-7,72,0,0,0,0,64};
 for(auto size:std::vector<std::pair<int,int>>{{2,2},{6,5},{18,10},{1272,720},{1280,720},{2552,19},{4152,7},{4152,3120},{2552,1920}})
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
 puts("Fused production colour/NV12: 36 exact RGB/Y/UV/padding/canary cases and invalid inputs passed");
}
