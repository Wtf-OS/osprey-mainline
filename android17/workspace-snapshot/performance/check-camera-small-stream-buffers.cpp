
#include <algorithm>
#include <cassert>
#include <cstdio>
namespace formats { enum { NV12, RAW }; }
struct Config { unsigned bufferCount; struct { unsigned width,height; } size; int pixelFormat; };
struct Data { bool swIsp_; };
static constexpr unsigned int kNumBuffersDefault = 2;
static constexpr unsigned int kNumBuffersMax = 32;
unsigned count(unsigned requested, unsigned width, unsigned height, int format, bool isp) {
 Config cfg{requested,{width,height},format};Data data{isp};Data*data_=&data;
		const unsigned int bufferCount = cfg.bufferCount;
		if (!bufferCount)
			/* Small converted streams need enough requests to cover ISP and codec latency. */
			cfg.bufferCount = data_->swIsp_ && cfg.pixelFormat == formats::NV12 &&
					  cfg.size.width * cfg.size.height <= 2000000 ? 4 : kNumBuffersDefault;
		else if (bufferCount > kNumBuffersMax)
			cfg.bufferCount = kNumBuffersMax;

		/* Full-resolution soft-ISP frames must fit alongside Android on 1 GB. */
		if (data_->swIsp_ && cfg.size.width * cfg.size.height > 8000000)
			cfg.bufferCount = std::min(cfg.bufferCount, 2U);


 return cfg.bufferCount;
}
int main() {
 assert(count(0,1280,720,formats::NV12,true)==4);
 assert(count(0,1272,720,formats::NV12,true)==4);
 assert(count(0,1280,720,formats::NV12,false)==2);
 assert(count(0,1280,720,formats::RAW,true)==2);
 assert(count(0,4152,3120,formats::NV12,true)==2);
 assert(count(0,2552,1920,formats::NV12,true)==2);
 for(unsigned n:{1u,2u,3u,4u,16u,32u})assert(count(n,1280,720,formats::NV12,true)==n);
 assert(count(33,1280,720,formats::NV12,true)==32);
 assert(count(32,4152,3120,formats::NV12,true)==2);
 assert(count(32,4152,3120,formats::NV12,false)==32);
 assert(count(0,2000,1000,formats::NV12,true)==4);
 assert(count(0,2001,1000,formats::NV12,true)==2);
 puts("Production buffer policy: small NV12, explicit counts, format/ISP gates and large-frame cap passed");
}
