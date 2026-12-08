
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <ctime>
#include <optional>
#include <sstream>
#include <string>
#include <type_traits>
#include <vector>
#define LOG(a,b) std::ostringstream()
static uint64_t fakeNow=0;
static int fakeClock(clockid_t,timespec*t){t->tv_sec=fakeNow/1000000000;t->tv_nsec=fakeNow%1000000000;return 0;}
#define clock_gettime fakeClock
struct Rectangle {int value=0;bool operator==(const Rectangle&) const=default;};
template<typename T>struct Key{int id;};
namespace controls {
enum{AfModeManual=0,AfModeAuto=1,AfModeContinuous=2};
enum{AfStateIdle=0,AfStateScanning=1,AfStateFocused=2,AfStateFailed=3};
enum{AfPauseImmediate=0,AfPauseDeferred=1,AfPauseResume=2};
enum{AfPauseStateRunning=0,AfPauseStatePausing=1,AfPauseStatePaused=2};
enum{AfTriggerStart=0,AfTriggerCancel=1};
constexpr Key<int> AfMode{0},AfPause{1},AfTrigger{2};
constexpr Key<std::vector<Rectangle>> AfWindows{3};
}
struct ControlList {
 std::optional<int>mode,pause,trigger;std::optional<std::vector<Rectangle>> windows;
 template<typename T>std::optional<T>get(Key<T>key)const {
  if constexpr(std::is_same_v<T,int>)return key.id==0?mode:key.id==1?pause:trigger;
  else return windows;
 }
};
struct Lens{int position=192,calls=0;bool fail=false;int setFocusPosition(int p){assert(p>=0&&p<=511);calls++;if(fail)return -1;position=p;return 0;}};
struct Sensor{Lens lens;std::string model(){return "s5k3m2";}Lens*focusLens(){return &lens;}};
struct Focus {
 Sensor storage;Sensor*sensor_=&storage;
 int focusMode_=controls::AfModeContinuous,focusState_=controls::AfStateFocused;
 int focusPauseState_=controls::AfPauseStateRunning;
 Rectangle focusWindow_{1},focusScanWindow_{1},focusReferenceWindow_{1};
 int focusScanPosition_=-1,focusBestPosition_=192,focusStart_=0,focusEnd_=511,focusStep_=64;
 bool focusLocal_=false,focusSettling_=false,focusLocalShifted_=false;
 double focusBestScore_=1,focusStartScore_=-1;
 uint64_t focusValidAfter_=0,focusMonitorAfter_=0;
 double focusReferenceScore_=1,focusReferenceMean_=50,focusMonitorMean_=50;
 unsigned focusSceneSamples_=0;
 double focusBrightnessMean_=0;unsigned focusBrightnessSamples_=0;uint64_t focusBrightnessDeadline_=0;
 double focusScanMean_=0;unsigned focusExposureRestarts_=0;
 void startFocusScan(bool preserveWindow=false);bool focusNeedsScan(double,double,uint64_t);void focusControls(const ControlList&);
 void sample(double score,double mean,uint64_t nowNs) {
  fakeNow=nowNs;
    const bool monitoring = focusScanPosition_ < 0 && focusMode_ == controls::AfModeContinuous &&
                            focusPauseState_ == controls::AfPauseStateRunning;
    if ((focusScanPosition_ < 0 && !monitoring) || focusPauseState_ == controls::AfPauseStatePaused)
        return;

    if (monitoring) {
        if (focusNeedsScan(score, mean, nowNs)) {
            if (focusWindow_ != focusReferenceWindow_ || score < focusReferenceScore_ * 0.35 ||
                score > focusReferenceScore_ * 1.75 || std::abs(mean - focusReferenceMean_) > focusReferenceMean_ * 0.3)
                focusState_ = controls::AfStateIdle;
            LOG(SimplePipeline, Info) << "Osprey continuous AF scene change contrast " << score << " mean-y " << mean;
            startFocusScan();
        }
        return;
    }

 }
 void scanSample(double mean,uint64_t nowNs) {
  fakeNow=nowNs;
    if (!focusScanMean_)
        focusScanMean_ = mean;
    if (mean <= 20 || std::abs(mean - focusScanMean_) > focusScanMean_ * 0.2) {
        LOG(SimplePipeline, Info) << "Osprey AF exposure changed from " << focusScanMean_ << " to " << mean;
        if (mean <= 20)
            focusLocal_ = false;
        startFocusScan(true);
        return;
    }

 }
 void settled(double score,double mean,uint64_t nowNs) {
  fakeNow=nowNs;
        focusScanPosition_ = -1;
        focusState_ = focusBestScore_ > 0 && score >= focusBestScore_ * 0.8 ? controls::AfStateFocused : controls::AfStateFailed;
        focusReferenceScore_ = score;
        focusReferenceMean_ = mean;
        focusMonitorMean_ = mean;
        focusReferenceWindow_ = focusScanWindow_;
        focusMonitorAfter_ = nowNs + (focusState_ == controls::AfStateFocused ? 500000000ULL : 2000000000ULL);
        focusSceneSamples_ = 0;

 }
 void finish(int previousFocusState) {
	if (focusPauseState_ == controls::AfPauseStatePausing && focusScanPosition_ < 0)
		focusPauseState_ = controls::AfPauseStatePaused;
	if (focusState_ == controls::AfStateFailed && previousFocusState != controls::AfStateFailed) {
		timespec now;
		clock_gettime(CLOCK_MONOTONIC, &now);
		focusMonitorAfter_ = uint64_t(now.tv_sec) * 1000000000ULL + now.tv_nsec + 2000000000ULL;
	}

 }
};
void Focus::startFocusScan(bool preserveWindow)
{
    timespec monitorNow;
    clock_gettime(CLOCK_MONOTONIC, &monitorNow);
    focusMonitorAfter_ = uint64_t(monitorNow.tv_sec) * 1000000000ULL + monitorNow.tv_nsec + 2000000000ULL;
    focusSceneSamples_ = 0;
    focusScanMean_ = 0;
    if (preserveWindow) {
        if (++focusExposureRestarts_ > 2) {
            focusScanPosition_ = -1;
            focusState_ = controls::AfStateFailed;
            focusSettling_ = false;
            return;
        }
    } else {
        focusExposureRestarts_ = 0;
    }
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
            focusBrightnessMean_ = 0;
            focusBrightnessSamples_ = 0;
            focusBrightnessDeadline_ = 0;
            timespec now;
            clock_gettime(CLOCK_MONOTONIC, &now);
            focusValidAfter_ = std::max<uint64_t>(focusValidAfter_, uint64_t(now.tv_sec) * 1000000000ULL + now.tv_nsec + 150000000ULL);
            focusState_ = controls::AfStateScanning;
}
bool Focus::focusNeedsScan(double score, double mean, uint64_t nowNs)
{
    if (nowNs < focusMonitorAfter_)
        return false;
    focusMonitorAfter_ = nowNs + 250000000ULL;
    const bool stable = focusMonitorMean_ > 20 && std::abs(mean - focusMonitorMean_) <= focusMonitorMean_ * 0.1;
    focusMonitorMean_ = mean;
    if (mean <= 20 || score <= 0 || !std::isfinite(mean) || !std::isfinite(score)) {
        focusSceneSamples_ = 0;
        return false;
    }
    if (focusReferenceScore_ <= 0) {
        focusReferenceScore_ = score;
        focusReferenceMean_ = mean;
        focusReferenceWindow_ = focusWindow_;
    }
    // shortcut: contrast/luma changes approximate a scene change until motion/AE statistics are available.
    const bool changed = focusWindow_ != focusReferenceWindow_ ||
        score < focusReferenceScore_ * 0.65 || score > focusReferenceScore_ * 1.75 ||
        std::abs(mean - focusReferenceMean_) > focusReferenceMean_ * 0.3 ||
        focusState_ == controls::AfStateIdle || focusState_ == controls::AfStateFailed;
    focusSceneSamples_ = stable && changed ? focusSceneSamples_ + 1 : 0;
    if (focusSceneSamples_ < 3)
        return false;
    focusSceneSamples_ = 0;
    return true;
}
void Focus::focusControls(const ControlList &ctrls)
{
    const auto pause = ctrls.get(controls::AfPause);
    if (sensor_->model() != "s5k3m2" || !sensor_->focusLens())
        return;
    if (auto windows = ctrls.get(controls::AfWindows))
        focusWindow_ = windows->empty() ? Rectangle{} : (*windows)[0];
    if (auto mode = ctrls.get(controls::AfMode)) {
        if (*mode != focusMode_) {
            focusMode_ = *mode;
            focusScanPosition_ = -1;
            focusState_ = controls::AfStateIdle;
            focusPauseState_ = controls::AfPauseStateRunning;
            focusReferenceScore_ = 0;
            if (focusMode_ == controls::AfModeContinuous &&
                (!pause || *pause != controls::AfPauseImmediate))
                startFocusScan();
        }
    }
    if (focusMode_ == controls::AfModeContinuous) {
        if (pause && *pause == controls::AfPauseImmediate)
            focusPauseState_ = controls::AfPauseStatePaused;
        else if (pause && *pause == controls::AfPauseResume)
            focusPauseState_ = controls::AfPauseStateRunning;
        if (focusPauseState_ == controls::AfPauseStateRunning && focusWindow_ != focusScanWindow_)
            startFocusScan();
        if (pause && *pause != controls::AfPauseResume && focusPauseState_ != controls::AfPauseStatePaused)
            focusPauseState_ = *pause == controls::AfPauseDeferred && focusScanPosition_ >= 0 ?
                controls::AfPauseStatePausing : controls::AfPauseStatePaused;
        return;
    }
    if (auto trigger = ctrls.get(controls::AfTrigger)) {
        if (*trigger == controls::AfTriggerCancel) {
            focusScanPosition_ = -1;
            focusState_ = controls::AfStateIdle;
        } else if (focusMode_ == controls::AfModeAuto && focusScanPosition_ < 0) {
            startFocusScan();
        }
    }
}
int main(){
 {Focus f;fakeNow=1000000000;f.startFocusScan();f.focusLocalShifted_=true;const int start=f.focusStart_,end=f.focusEnd_;f.focusScanMean_=50;f.scanSample(70,1500000000);assert(f.focusLocalShifted_&&f.focusStart_==start&&f.focusEnd_==end);f.startFocusScan();assert(!f.focusLocalShifted_);}

 {Focus f;for(unsigned i=1;i<=30;i++)f.sample(1,50,i*250000000ULL);assert(f.storage.lens.calls==0);}
 {Focus f;f.sample(0.3,50,250000000);f.sample(1,50,500000000);f.sample(1,50,750000000);assert(!f.storage.lens.calls);}
 {Focus f;for(unsigned i=1;i<=3;i++)f.sample(0.3,50,i*250000000ULL);assert(f.focusState_==controls::AfStateScanning&&!f.focusLocal_&&f.storage.lens.position==0);}
 {Focus f;for(unsigned i=1;i<=3;i++)f.sample(0.5,50,i*250000000ULL);assert(f.focusLocal_&&f.storage.lens.position==144);}
 {Focus f;f.sample(1,80,250000000);f.sample(1,80,500000000);f.sample(1,80,750000000);assert(!f.storage.lens.calls);f.sample(1,80,1000000000);assert(!f.focusLocal_&&f.storage.lens.calls==1);}
 {Focus f;f.focusWindow_={2};for(unsigned i=1;i<=3;i++)f.sample(1,50,i*250000000ULL);assert(!f.focusLocal_&&f.focusScanWindow_.value==2);}
 {Focus f;for(unsigned i=1;i<=20;i++)f.sample(0,16,i*250000000ULL);assert(!f.storage.lens.calls);}
 {Focus f;f.focusMonitorAfter_=1000000000;for(unsigned i=1;i<=3;i++)f.sample(0.3,50,i*250000000ULL);assert(!f.storage.lens.calls);}
 for(int mode:{controls::AfModeManual,controls::AfModeAuto}){Focus f;f.focusMode_=mode;for(unsigned i=1;i<=5;i++)f.sample(0.3,50,i*250000000ULL);assert(!f.storage.lens.calls);}
 {Focus f;ControlList c;c.pause=controls::AfPauseDeferred;f.focusControls(c);assert(f.focusPauseState_==controls::AfPauseStatePaused);for(unsigned i=1;i<=5;i++)f.sample(0.3,50,i*250000000ULL);assert(!f.storage.lens.calls);c.pause=controls::AfPauseResume;f.focusControls(c);assert(f.focusPauseState_==controls::AfPauseStateRunning);}
 {Focus f;f.focusScanPosition_=64;f.focusState_=controls::AfStateScanning;ControlList c;c.pause=controls::AfPauseDeferred;f.focusControls(c);assert(f.focusPauseState_==controls::AfPauseStatePausing);f.settled(1,50,1000000000);f.finish(controls::AfStateScanning);assert(f.focusPauseState_==controls::AfPauseStatePaused);}
 {Focus f;f.focusScanPosition_=64;f.focusState_=controls::AfStateScanning;ControlList c;c.pause=controls::AfPauseImmediate;f.focusControls(c);assert(f.focusPauseState_==controls::AfPauseStatePaused);c.pause=controls::AfPauseDeferred;f.focusControls(c);assert(f.focusPauseState_==controls::AfPauseStatePaused);c.pause=controls::AfPauseResume;f.focusControls(c);assert(f.focusPauseState_==controls::AfPauseStateRunning&&f.focusScanPosition_==64);}
 {Focus f;ControlList c;c.mode=controls::AfModeAuto;f.focusControls(c);assert(f.focusState_==controls::AfStateIdle&&!f.storage.lens.calls);c.mode=controls::AfModeContinuous;f.focusControls(c);assert(f.focusState_==controls::AfStateScanning&&f.storage.lens.calls==1);}
 {Focus f;f.focusMode_=controls::AfModeAuto;ControlList c;c.trigger=controls::AfTriggerStart;f.focusControls(c);assert(f.focusState_==controls::AfStateScanning);c.trigger=controls::AfTriggerCancel;f.focusControls(c);assert(f.focusState_==controls::AfStateIdle&&f.focusScanPosition_==-1);}
 {Focus f;f.focusValidAfter_=9000000000;fakeNow=1000000000;f.startFocusScan();assert(f.focusValidAfter_==9000000000);}
 {Focus f;f.storage.lens.fail=true;fakeNow=1000000000;f.startFocusScan();assert(f.focusState_==controls::AfStateFailed&&f.focusMonitorAfter_>=3000000000);}
 {Focus f;f.focusPauseState_=controls::AfPauseStatePausing;f.focusState_=controls::AfStateFailed;f.focusScanPosition_=-1;fakeNow=1000000000;f.finish(controls::AfStateScanning);assert(f.focusPauseState_==controls::AfPauseStatePaused&&f.focusMonitorAfter_==3000000000);}
 {Focus f;f.settled(0.3,50,1000000000);assert(f.focusState_==controls::AfStateFailed&&f.focusMonitorAfter_==3000000000);}
 {Focus f;ControlList c;c.windows=std::vector<Rectangle>{{2}};c.pause=controls::AfPauseDeferred;f.focusControls(c);assert(f.focusState_==controls::AfStateScanning&&f.focusPauseState_==controls::AfPauseStatePausing&&f.focusScanWindow_.value==2);}
 {Focus f;f.focusPauseState_=controls::AfPauseStatePaused;ControlList c;c.windows=std::vector<Rectangle>{{2}};f.focusControls(c);assert(!f.storage.lens.calls&&f.focusScanWindow_.value==1);c.pause=controls::AfPauseResume;f.focusControls(c);assert(f.storage.lens.calls==1&&f.focusScanWindow_.value==2);}
 {Focus f;f.focusState_=controls::AfStateScanning;f.focusWindow_={2};f.focusScanWindow_={1};f.scanSample(20.3161,1000000000);assert(f.focusScanMean_==20.3161);f.scanSample(70,1200000000);assert(f.focusExposureRestarts_==1&&f.focusScanPosition_==0&&f.focusScanWindow_.value==1&&!f.focusLocal_);}
 {Focus f;f.focusState_=controls::AfStateScanning;f.scanSample(50,1000000000);f.scanSample(55,1100000000);assert(!f.focusExposureRestarts_);f.scanSample(61,1200000000);assert(f.focusExposureRestarts_==1);}
 {Focus f;f.focusState_=controls::AfStateScanning;f.scanSample(16,1000000000);assert(f.focusExposureRestarts_==1&&f.focusStep_==64);}
 {Focus f;f.focusState_=controls::AfStateScanning;for(int i=0;i<3;i++)f.startFocusScan(true);assert(f.focusState_==controls::AfStateFailed&&f.focusScanPosition_==-1&&!f.focusSettling_);f.startFocusScan();assert(f.focusExposureRestarts_==0&&f.focusState_==controls::AfStateScanning);}
 {Focus f;ControlList c;c.windows=std::vector<Rectangle>{{2}};c.pause=controls::AfPauseImmediate;f.focusControls(c);assert(f.focusPauseState_==controls::AfPauseStatePaused&&!f.storage.lens.calls);c.pause=controls::AfPauseResume;f.focusControls(c);assert(f.storage.lens.calls==1&&f.focusScanWindow_.value==2);}
 {Focus f;f.focusMode_=controls::AfModeAuto;ControlList c;c.mode=controls::AfModeContinuous;c.pause=controls::AfPauseImmediate;c.windows=std::vector<Rectangle>{{2}};f.focusControls(c);assert(f.focusPauseState_==controls::AfPauseStatePaused&&!f.storage.lens.calls&&f.focusScanPosition_==-1);}

 // Restart at the original local bounds, not around a transient intermediate peak.
 for(int best:{0,192,511}){
  Focus f;f.focusBestPosition_=best;fakeNow=1000000000;f.startFocusScan();
  const int start=f.focusStart_,end=f.focusEnd_;assert(f.focusLocal_);
  f.focusBestPosition_=std::min(end,start+16);f.focusBestScore_=2;f.focusStartScore_=1;
  f.focusScanMean_=115.764;f.scanSample(145.649,1500000000);
  assert(f.focusLocal_&&f.focusStart_==start&&f.focusEnd_==end&&f.focusStep_==16);
  assert(f.focusScanPosition_==start&&f.storage.lens.position==start&&f.focusBestScore_==-1&&f.focusStartScore_==-1);
  assert(f.focusExposureRestarts_==1&&f.focusScanMean_==0&&f.focusValidAfter_>=1650000000);
  f.focusScanMean_=156.421;f.scanSample(92.9853,1800000000);
  assert(f.focusLocal_&&f.focusStart_==start&&f.focusEnd_==end&&f.focusExposureRestarts_==2);
  const int calls=f.storage.lens.calls;f.startFocusScan(true);
  assert(f.focusState_==controls::AfStateFailed&&f.focusScanPosition_==-1&&f.storage.lens.calls==calls);
 }
 {Focus f;f.focusState_=controls::AfStateScanning;f.focusLocal_=false;f.focusStart_=144;f.focusEnd_=240;f.focusStep_=16;fakeNow=1000000000;f.startFocusScan(true);assert(!f.focusLocal_&&f.focusStart_==0&&f.focusEnd_==511&&f.focusStep_==64);}
 {Focus f;fakeNow=1000000000;f.startFocusScan();f.focusWindow_={2};f.startFocusScan(true);assert(f.focusLocal_&&f.focusScanWindow_.value==1);f.startFocusScan();assert(!f.focusLocal_&&f.focusScanWindow_.value==2&&f.focusStart_==0);}
 {Focus f;fakeNow=1000000000;f.startFocusScan();assert(f.focusLocal_);f.focusScanMean_=50;f.scanSample(16,1500000000);assert(!f.focusLocal_&&f.focusStep_==64&&f.focusScanPosition_==0&&f.focusBrightnessSamples_==0);}
 puts("Production CAF: scene stability, contrast/ROI/brightness, dark/cooldown, AUTO/OFF, immediate/deferred pause/resume, scan and lens-error cases passed");
}
