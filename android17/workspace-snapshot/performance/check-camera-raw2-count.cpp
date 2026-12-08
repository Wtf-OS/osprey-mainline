#include <cassert>
struct Size{unsigned width,height;};
struct Config{Size size;};
struct Data{bool swIsp_;unsigned conversionBufferCount_;};
unsigned count(bool software,Size size){Config inputCfg{size};Data storage{software,0};Data *data=&storage;constexpr unsigned kNumInternalBuffers=2;data->conversionBufferCount_ = data->swIsp_ ?
		(inputCfg.size.width * inputCfg.size.height <= 8000000 ? 4 : 2) : kNumInternalBuffers;return data->conversionBufferCount_;}
int main(){assert(count(true,{1272,720})==4);assert(count(true,{2552,1920})==4);assert(count(true,{4000,2000})==4);assert(count(true,{4001,2000})==2);assert(count(true,{4152,3120})==2);assert(count(false,{4152,3120})==2);}
