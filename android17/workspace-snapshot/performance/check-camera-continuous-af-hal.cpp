
#include <algorithm>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <map>
#include <optional>
#include <vector>
#include <system/camera_metadata_tags.h>
struct Key {int id;};
namespace controls {
enum{AfModeManual=0,AfModeAuto=1,AfModeContinuous=2};
enum{AfStateIdle=0,AfStateScanning=1,AfStateFocused=2,AfStateFailed=3};
enum{AfPauseImmediate=0,AfPauseDeferred=1,AfPauseResume=2};
enum{AfPauseStateRunning=0,AfPauseStatePausing=1,AfPauseStatePaused=2};
enum{AfTriggerStart=0,AfTriggerCancel=1};
constexpr Key AfMode{0},AfPause{1},AfTrigger{2},AfState{3},AfPauseState{4};
}
struct Value {int value;template<typename T>T get()const{return value;}};
struct Info {int value;Value max()const{return {value};}};
using InfoMap=std::map<const Key*,Info>;
struct Camera {
 InfoMap map;
 Camera(bool lens,bool pause,int maximum=2){if(lens)map[&controls::AfMode]={maximum};if(pause)map[&controls::AfPause]={2};}
 const InfoMap&controls()const{return map;}
};
struct Entry {size_t count;struct{const uint8_t*u8;}data;};
struct Settings {
 std::map<int,std::vector<uint8_t>>data;
 bool getEntry(int key,Entry*out)const {auto it=data.find(key);if(it==data.end())return false;*out={it->second.size(),{it->second.data()}};return true;}
};
struct ControlList {
 std::map<int,int>data;
 void set(Key key,int value){data[key.id]=value;}
 std::optional<int>get(Key key)const {auto it=data.find(key.id);if(it==data.end())return {};return it->second;}
};
struct Result {
 std::map<int,uint8_t>data;
 void addEntry(int key,uint8_t value){data[key]=value;}
 void updateEntry(int key,uint8_t value){data[key]=value;}
};
static int translate(Camera*camera_,const Settings&settings,ControlList&controls){Entry entry;
    if (camera_->controls().count(&controls::AfMode)) {
        uint8_t requestedAfMode = ANDROID_CONTROL_AF_MODE_OFF;
        if (settings.getEntry(ANDROID_CONTROL_AF_MODE, &entry)) {
            if (entry.count != 1)
                return -EINVAL;
            requestedAfMode = *entry.data.u8;
            switch (requestedAfMode) {
            case ANDROID_CONTROL_AF_MODE_OFF:
                controls.set(controls::AfMode, controls::AfModeManual);
                break;
            case ANDROID_CONTROL_AF_MODE_AUTO:
                controls.set(controls::AfMode, controls::AfModeAuto);
                break;
            case ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO:
            case ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE:
                if (!camera_->controls().count(&controls::AfPause) ||
                    camera_->controls().at(&controls::AfMode).max().get<int32_t>() < controls::AfModeContinuous)
                    return -EINVAL;
                controls.set(controls::AfMode, controls::AfModeContinuous);
                break;
            default:
                return -EINVAL;
            }
        }
        if (settings.getEntry(ANDROID_CONTROL_AF_TRIGGER, &entry)) {
            if (entry.count != 1)
                return -EINVAL;
            if (*entry.data.u8 == ANDROID_CONTROL_AF_TRIGGER_START) {
                controls.set(controls::AfTrigger, controls::AfTriggerStart);
                if (camera_->controls().count(&controls::AfPause))
                    controls.set(controls::AfPause, requestedAfMode == ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO ?
                        controls::AfPauseImmediate : controls::AfPauseDeferred);
            } else if (*entry.data.u8 == ANDROID_CONTROL_AF_TRIGGER_CANCEL) {
                controls.set(controls::AfTrigger, controls::AfTriggerCancel);
                if (camera_->controls().count(&controls::AfPause))
                    controls.set(controls::AfPause, controls::AfPauseResume);
            }
        }
    }
 return 0;
}
static Result render(Camera*camera_,const ControlList&metadata,const Settings&settings){
 Entry entry;uint8_t value;Result result;Result*resultMetadata=&result;
    const int afMode = metadata.get(controls::AfMode).value_or(controls::AfModeManual);
    value = afMode == controls::AfModeAuto ? ANDROID_CONTROL_AF_MODE_AUTO :
        afMode == controls::AfModeContinuous ? ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE : ANDROID_CONTROL_AF_MODE_OFF;
    if (camera_->controls().count(&controls::AfMode) && settings.getEntry(ANDROID_CONTROL_AF_MODE, &entry) && entry.count == 1)
        value = *entry.data.u8;
    resultMetadata->addEntry(ANDROID_CONTROL_AF_MODE, value);
    const bool continuousAf = value == ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE ||
                              value == ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO;
    const bool lockedAf = metadata.get(controls::AfPauseState).value_or(controls::AfPauseStateRunning) == controls::AfPauseStatePaused;

    const bool autofocus = value != ANDROID_CONTROL_AF_MODE_OFF;
    value = ANDROID_CONTROL_AF_STATE_INACTIVE;
    if (autofocus) {
        const int state = metadata.get(controls::AfState).value_or(controls::AfStateIdle);
        if (continuousAf && !lockedAf) {
            switch (state) {
            case controls::AfStateScanning: value = ANDROID_CONTROL_AF_STATE_PASSIVE_SCAN; break;
            case controls::AfStateFocused: value = ANDROID_CONTROL_AF_STATE_PASSIVE_FOCUSED; break;
            case controls::AfStateFailed: value = ANDROID_CONTROL_AF_STATE_PASSIVE_UNFOCUSED; break;
            default: break;
            }
        } else {
            switch (state) {
            case controls::AfStateScanning: value = continuousAf ? ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED : ANDROID_CONTROL_AF_STATE_ACTIVE_SCAN; break;
            case controls::AfStateFocused: value = ANDROID_CONTROL_AF_STATE_FOCUSED_LOCKED; break;
            case controls::AfStateFailed: value = ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED; break;
            default: if (continuousAf && lockedAf) value = ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED; break;
            }
        }
    }
    resultMetadata->addEntry(ANDROID_CONTROL_AF_STATE, value);
    value = settings.getEntry(ANDROID_CONTROL_AF_TRIGGER, &entry) && entry.count == 1 ? *entry.data.u8 : uint8_t(ANDROID_CONTROL_AF_TRIGGER_IDLE);
    resultMetadata->addEntry(ANDROID_CONTROL_AF_TRIGGER, value);

 return result;
}
static std::vector<uint8_t> available(const InfoMap&controlsInfo){
	std::vector<uint8_t> availableAfModes = {
		ANDROID_CONTROL_AF_MODE_OFF,
	};
	if (controlsInfo.count(&controls::AfMode)) {
		availableAfModes.push_back(ANDROID_CONTROL_AF_MODE_AUTO);
		if (controlsInfo.count(&controls::AfPause) &&
		    controlsInfo.at(&controls::AfMode).max().get<int32_t>() >= controls::AfModeContinuous) {
			availableAfModes.push_back(ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE);
			availableAfModes.push_back(ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO);
		}
	}

 return availableAfModes;
}
static int videoDefault(Camera*camera_) {
 Result result;Result*previewTemplate=&result;
 previewTemplate->addEntry(ANDROID_CONTROL_AF_MODE,camera_->controls().count(&controls::AfMode)?ANDROID_CONTROL_AF_MODE_AUTO:ANDROID_CONTROL_AF_MODE_OFF);
	if (camera_->controls().count(&controls::AfMode) &&
	    camera_->controls().count(&controls::AfPause) &&
	    camera_->controls().at(&controls::AfMode).max().get<int32_t>() >= controls::AfModeContinuous) {
		const uint8_t afMode = ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO;
		previewTemplate->updateEntry(ANDROID_CONTROL_AF_MODE, afMode);
	}

 return result.data[ANDROID_CONTROL_AF_MODE];
}
int main(){
 for(bool lens:{false,true})for(bool pause:{false,true})for(int maximum:{1,2}) {
  Camera camera(lens,pause,maximum);auto modes=available(camera.controls());
  bool caf=lens&&pause&&maximum>=2;
  assert(videoDefault(&camera)==(caf?ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO:lens?ANDROID_CONTROL_AF_MODE_AUTO:ANDROID_CONTROL_AF_MODE_OFF));
  assert((std::find(modes.begin(),modes.end(),ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE)!=modes.end())==caf);
  assert((std::find(modes.begin(),modes.end(),ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO)!=modes.end())==caf);
  for(int mode:{0,1,3,4,99})for(int trigger:{0,1,2}) {
   Settings s;s.data[ANDROID_CONTROL_AF_MODE]={uint8_t(mode)};s.data[ANDROID_CONTROL_AF_TRIGGER]={uint8_t(trigger)};
   ControlList c;int rc=translate(&camera,s,c);
   bool supported=!lens||mode==0||mode==1||((mode==3||mode==4)&&caf);
   assert(rc==(supported?0:-EINVAL));
   if(lens&&supported){assert(c.get(controls::AfMode)==(mode==0?0:mode==1?1:2));if(trigger&&pause)assert(c.get(controls::AfPause)==(trigger==1?(mode==3?0:1):2));}
  }
 }
 Camera rear(true,true),front(false,false);
 for(int mode:{0,1,3,4})for(int state:{0,1,2,3})for(int pause:{0,1,2}) {
  ControlList m;m.set(controls::AfMode,mode==0?0:mode==1?1:2);m.set(controls::AfState,state);m.set(controls::AfPauseState,pause);
  Settings s;s.data[ANDROID_CONTROL_AF_MODE]={uint8_t(mode)};s.data[ANDROID_CONTROL_AF_TRIGGER]={ANDROID_CONTROL_AF_TRIGGER_IDLE};
  auto r=render(&rear,m,s);assert(r.data[ANDROID_CONTROL_AF_MODE]==mode);
  int expected=0;
  if(mode==1)expected=state==1?3:state==2?4:state==3?5:0;
  if((mode==3||mode==4)&&pause!=2)expected=state==1?1:state==2?2:state==3?6:0;
  if((mode==3||mode==4)&&pause==2)expected=state==2?4:5;
  assert(r.data[ANDROID_CONTROL_AF_STATE]==expected);
 }
 for(int key:{ANDROID_CONTROL_AF_MODE,ANDROID_CONTROL_AF_TRIGGER})for(unsigned count:{0u,2u}) {
  Settings s;s.data[key]=std::vector<uint8_t>(count,1);ControlList m;
  assert(translate(&rear,s,m)==-EINVAL);
  auto r=render(&front,m,s);assert(r.data[ANDROID_CONTROL_AF_MODE]==ANDROID_CONTROL_AF_MODE_OFF);
 }
 Settings empty;ControlList m;assert(render(&front,m,empty).data[ANDROID_CONTROL_AF_STATE]==ANDROID_CONTROL_AF_STATE_INACTIVE);
 puts("Production Android CAF: capability gating, mode rejection, start/cancel, passive/locked states, fixed-focus and empty metadata passed");
}
