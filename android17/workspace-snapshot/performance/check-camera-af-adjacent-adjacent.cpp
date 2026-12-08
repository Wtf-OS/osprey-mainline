#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <ctime>
#include <sstream>
#define LOG(a,b) std::ostringstream()
namespace controls {enum {AfStateIdle,AfStateFocused,AfStateFailed};}
struct CameraLens {int position=0,travel=0,calls=0;bool fail=false;int setFocusPosition(int p){assert(p>=0&&p<=511);if(fail)return -1;travel+=std::abs(p-position);++calls;position=p;return 0;}};
struct Sensor {CameraLens lens;CameraLens *focusLens(){return &lens;}};
struct Scan {
 Sensor storage;Sensor *sensor_=&storage;
 int focusState_=controls::AfStateFocused,focusWindow_=1,focusScanWindow_=1;
 bool focusLocal_=false,focusSettling_=false,focusLocalShifted_=false;
 int focusStart_=0,focusEnd_=511,focusStep_=64,focusScanPosition_=-1,focusBestPosition_=192;
 double focusBrightnessMean_=0;unsigned focusBrightnessSamples_=0;uint64_t focusBrightnessDeadline_=0;double focusBestScore_=1,focusStartScore_=-1;uint64_t focusValidAfter_=0;
 void start(int window) {
 focusWindow_=window;bool preserveWindow=false;
    if (!preserveWindow) {
        focusLocalShifted_ = false;
        focusLocal_ = focusState_ == controls::AfStateFocused &&
                      focusBestScore_ > 0 && focusWindow_ == focusScanWindow_;
        focusScanWindow_ = focusWindow_;
        focusStart_ = focusLocal_ ? std::max(0, focusBestPosition_ - 48) : 0;
        focusEnd_ = focusLocal_ ? std::min(511, focusBestPosition_ + 48) : 511;
    } else if (!focusLocal_) {
        // Discard coarse/refinement scores after an exposure change, retaining local bounds only.
        focusStart_ = 0;
        focusEnd_ = 511;
    }
    focusStartScore_ = -1;
    focusStep_ = focusLocal_ ? 16 : 64;
            if (sensor_->focusLens()->setFocusPosition(focusStart_)) {
                focusState_ = controls::AfStateFailed;
                return;
            }
            focusScanPosition_ = focusStart_;
            focusBestPosition_ = focusStart_;
            focusBestScore_ = -1;
            focusSettling_ = false;
 }
 void sample(double score) {
 timespec now;
    if (score > focusBestScore_) {
        focusBestScore_ = score;
        focusBestPosition_ = focusScanPosition_;
    }
    if (focusScanPosition_ == focusStart_)
        focusStartScore_ = score;
    CameraLens *lens = sensor_->focusLens();
    const int previousPosition = focusScanPosition_;
    if (focusScanPosition_ >= focusEnd_) {
        const bool edgePeak = focusLocal_ &&
            ((focusBestPosition_ == focusStart_ && focusStart_ > 0) ||
             (focusBestPosition_ == focusEnd_ && focusEnd_ < 511));
        // Try one adjacent local window before sweeping through the full lens range.
        if (edgePeak && !focusLocalShifted_) {
            const int centre = focusBestPosition_;
            focusStart_ = std::max(0, centre - 48);
            focusEnd_ = std::min(511, centre + 48);
            focusScanPosition_ = focusStart_;
            focusStartScore_ = -1;
            focusBestPosition_ = focusStart_;
            focusBestScore_ = -1;
            focusLocalShifted_ = true;
            LOG(SimplePipeline, Info) << "Osprey AF adjacent window " << focusStart_ << ".." << focusEnd_;
        // Compare this scan's peak with its own edges, not contrast from a different scene.
        // shortcut: 5% prominence; recalibrate against moving low-texture scenes.
        } else if (focusLocal_ &&
            ((focusBestPosition_ == focusStart_ && focusStart_ > 0) ||
             (focusBestPosition_ == focusEnd_ && focusEnd_ < 511) ||
             focusBestScore_ <= std::max(focusStart_ > 0 ? focusStartScore_ : 0.0,
                                        focusEnd_ < 511 ? score : 0.0) * 1.05)) {
            focusLocal_ = false;
            focusStart_ = 0;
            focusScanPosition_ = 0;
            focusBrightnessMean_ = 0;
            focusBrightnessSamples_ = 0;
            focusBrightnessDeadline_ = 0;
            focusEnd_ = 511;
            focusStep_ = 64;
            focusBestPosition_ = 0;
            focusBestScore_ = -1;
        } else if (focusStep_ == 64) {
            // Refine around the coarse maximum instead of scanning every position.
            focusScanPosition_ = std::max(0, focusBestPosition_ - 48);
            focusEnd_ = std::min(511, focusBestPosition_ + 48);
            focusStep_ = 16;
            focusBestScore_ = -1;
        } else {
            focusScanPosition_ = focusBestPosition_;
            focusSettling_ = true;
        }
    } else {
        focusScanPosition_ = std::min(focusScanPosition_ + focusStep_, focusEnd_);
    }
    if (lens->setFocusPosition(focusScanPosition_)) {
        focusScanPosition_ = -1;
        focusState_ = controls::AfStateFailed;
        return;
    }
    clock_gettime(CLOCK_MONOTONIC, &now);
    const uint64_t settleNs = focusSettling_ ||
        std::abs(focusScanPosition_ - previousPosition) >= 64 ? 150000000ULL : 80000000ULL;
    focusValidAfter_ = uint64_t(now.tv_sec) * 1000000000ULL + now.tv_nsec + settleNs;
 }
 int run(int peak,double height=1) {
  int samples=0;
  while(!focusSettling_&&focusScanPosition_>=0){assert(++samples<100);double d=(focusScanPosition_-peak)/60.0;sample(height*std::exp(-d*d));}
  return samples;
 }
};
int main(){
 {Scan x;x.start(1);assert(x.focusLocal_&&x.focusScanPosition_==144&&x.focusEnd_==240);int n=x.run(192);assert(n==7&&x.focusBestPosition_==192&&x.storage.lens.position==192);}
 {Scan x;x.start(1);int n=x.run(352);assert(!x.focusLocal_&&n>7&&std::abs(x.focusBestPosition_-352)<=8);}
 {Scan x;x.start(1);int n=x.run(192,0.2);assert(x.focusLocal_&&n==7&&x.focusBestPosition_==192);}
 {Scan x;x.start(1);for(int i=0;i<7;i++)x.sample(i==3?0.205:0.2);assert(!x.focusLocal_&&x.focusScanPosition_==0);}
 {Scan x;x.focusBestPosition_=224;x.focusBestScore_=0.0339796;x.start(1);for(double score:{0.0222923,0.0246772,0.0243432,0.0217605,0.0179855,0.0143521,0.0114221})x.sample(score);assert(x.focusLocal_&&x.focusSettling_&&x.focusBestPosition_==192&&x.storage.lens.position==192);}
 {Scan x;x.start(2);assert(!x.focusLocal_&&x.focusScanPosition_==0);x.run(320);assert(x.focusBestPosition_==320);}
 {Scan x;x.focusState_=controls::AfStateIdle;x.start(1);assert(!x.focusLocal_&&x.focusStep_==64);x.run(192);assert(x.focusBestPosition_==192);}
 for(int peak:{0,511}){Scan x;x.focusBestPosition_=peak;x.start(1);x.run(peak);assert(x.focusLocal_&&x.focusBestPosition_==peak);}
 {Scan x;x.storage.lens.fail=true;x.start(1);assert(x.focusState_==controls::AfStateFailed);}
 {Scan x;x.start(1);x.storage.lens.fail=true;x.sample(0.1);assert(x.focusState_==controls::AfStateFailed&&x.focusScanPosition_==-1);}
 for(int peak:{128,240,256}){Scan x;x.start(1);int n=x.run(peak);assert(x.focusLocal_&&x.focusLocalShifted_&&n==14&&x.focusBestPosition_==peak);}
 for(int peak:{0,511}){Scan x;x.focusBestPosition_=peak;x.start(1);x.run(peak);assert(!x.focusLocalShifted_);}
 for(int previous:{0,64,128,192,256,320,384,448,511})for(int peak=0;peak<=511;peak+=7){Scan x;x.focusBestPosition_=previous;x.start(1);int n=x.run(peak);assert(n<40&&std::abs(x.focusBestPosition_-peak)<=8);}
 {Scan x;x.start(1);for(int i=0;i<7;i++)x.sample(i==6?0.201:0.2);assert(x.focusLocalShifted_&&x.focusLocal_);for(int i=0;i<7;i++)x.sample(i==6?0.201:0.2);assert(!x.focusLocal_&&x.focusScanPosition_==0);}
 for(int peak:{128,240,256}){Scan x;x.storage.lens.position=192;x.start(1);int n=x.run(peak);std::printf("AF_COST peak=%d samples=%d lens_calls=%d lens_travel=%d final=%d local=%d\n",peak,n,x.storage.lens.calls,x.storage.lens.travel,x.focusBestPosition_,x.focusLocal_);}
 puts("Production AF blocks: local peak, full fallback, low contrast, changed region, first scan, end stops and lens errors passed");
}
