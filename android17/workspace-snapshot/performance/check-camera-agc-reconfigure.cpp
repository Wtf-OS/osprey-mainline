#include <algorithm>
#include <chrono>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <map>
#include <limits>
constexpr int V4L2_CID_EXPOSURE=1;
struct Value {int value;template<class T>T get()const{return T(value);}};
struct Range {Value low,high;Value min()const{return low;}Value max()const{return high;}};
struct Duration {double us;template<class T>double get()const{return us;}};
struct Agc {bool autoExposureEnabled=true,autoGainEnabled=true;struct {uint32_t exposure=77;double gain=2;} automatic;};
struct Session {Duration lineDuration{20};double minAnalogueGain=1,maxAnalogueGain=16;};
struct Context {struct {Agc agc;}activeState;struct {Session agc;}configuration;std::map<int,Range>sensorControls{{1,{{1},{4000}}}};};
struct Check {
 Context context_;
 void apply(Agc previousAgc,double previousExposureUs){
	auto &agc = context_.activeState.agc;
	const auto &session = context_.configuration.agc;
	const double lineUs = session.lineDuration.get<std::micro>();
	if (previousAgc.autoExposureEnabled && previousAgc.autoGainEnabled &&
	    agc.autoExposureEnabled && agc.autoGainEnabled && lineUs > 0 &&
	    std::isfinite(previousExposureUs) && previousExposureUs > 0 &&
	    std::isfinite(previousAgc.automatic.gain) && previousAgc.automatic.gain > 0) {
		const auto &range = context_.sensorControls.find(V4L2_CID_EXPOSURE)->second;
		agc.automatic.exposure = static_cast<uint32_t>(std::lround(std::clamp(
			previousExposureUs / lineUs,
			double(range.min().get<int32_t>()), double(range.max().get<int32_t>()))));
		agc.automatic.gain = std::clamp(previousAgc.automatic.gain,
			double(session.minAnalogueGain), double(session.maxAnalogueGain));
	}

 }
};
int main(){
 Agc previous;previous.automatic.gain=16;
 Check normal;normal.apply(previous,30000);assert(normal.context_.activeState.agc.automatic.exposure==1500);assert(normal.context_.activeState.agc.automatic.gain==16);
 Check high;high.context_.configuration.agc.maxAnalogueGain=8;high.apply(previous,1000000);assert(high.context_.activeState.agc.automatic.exposure==4000);assert(high.context_.activeState.agc.automatic.gain==8);
 Check low;previous.automatic.gain=0.1;low.apply(previous,0.1);assert(low.context_.activeState.agc.automatic.exposure==1);assert(low.context_.activeState.agc.automatic.gain==1);
 previous.automatic.gain=16;
 for(double time:{0.0,-1.0,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}){Check c;c.apply(previous,time);assert(c.context_.activeState.agc.automatic.exposure==77);}
 for(double gain:{0.0,-1.0,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}){Check c;previous.automatic.gain=gain;c.apply(previous,30000);assert(c.context_.activeState.agc.automatic.exposure==77);}
 previous.automatic.gain=16;
 for(int disabled=0;disabled<4;disabled++){Check c;previous.autoExposureEnabled=disabled!=0;previous.autoGainEnabled=disabled!=1;c.context_.activeState.agc.autoExposureEnabled=disabled!=2;c.context_.activeState.agc.autoGainEnabled=disabled!=3;c.apply(previous,30000);assert(c.context_.activeState.agc.automatic.exposure==77);}
 previous.autoExposureEnabled=true;previous.autoGainEnabled=true;
 Check zero;zero.context_.configuration.agc.lineDuration.us=0;zero.apply(previous,30000);assert(zero.context_.activeState.agc.automatic.exposure==77);
 puts("AGC production carry: 16 conversion/clamp/manual/initial/invalid cases passed");
}
