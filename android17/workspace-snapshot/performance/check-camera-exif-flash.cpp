#include <cassert>
#include <cstdint>
#include <map>
#include <cstdio>
#include <system/camera_metadata_tags.h>
struct camera_metadata_ro_entry_t { struct {const uint8_t *u8;} data; };
struct Metadata {
 std::map<int,uint8_t> values;
 bool getEntry(int key, camera_metadata_ro_entry_t *entry) const {
  auto it=values.find(key);if(it==values.end())return false;
  entry->data.u8=&it->second;return true;
 }
};
struct Exif {
	enum Flash {
		/* bit 0 */
		Fired = 0x01,
		/* bits 1 and 2 */
		StrobeDetected = 0x04,
		StrobeNotDetected = 0x06,
		/* bits 3 and 4 */
		ModeCompulsoryFiring = 0x08,
		ModeCompulsorySuppression = 0x10,
		ModeAuto = 0x18,
		/* bit 5 */
		FlashNotPresent = 0x20,
		/* bit 6 */
		RedEye = 0x40,
	};
 int value=-1;
 void setFlash(Flash flash){value=flash;}
};
int tag(int state,int ae,int mode) {
 Metadata result{{{ANDROID_FLASH_STATE,uint8_t(state)},{ANDROID_FLASH_MODE,uint8_t(mode)}}};
 Metadata requestMetadata{{{ANDROID_CONTROL_AE_MODE,uint8_t(ae)}}};
 const Metadata *resultMetadata=&result;
 camera_metadata_ro_entry_t entry{};
 Exif exif;
	uint8_t flashState = resultMetadata->getEntry(ANDROID_FLASH_STATE, &entry) ?
		*entry.data.u8 : static_cast<uint8_t>(ANDROID_FLASH_STATE_READY);
	int flash = 0;
	if (flashState == ANDROID_FLASH_STATE_UNAVAILABLE) {
		flash = Exif::FlashNotPresent;
	} else {
		if (flashState == ANDROID_FLASH_STATE_FIRED ||
		    flashState == ANDROID_FLASH_STATE_PARTIAL)
			flash |= Exif::Fired;
		const uint8_t aeMode = requestMetadata.getEntry(ANDROID_CONTROL_AE_MODE, &entry) ?
			*entry.data.u8 : static_cast<uint8_t>(ANDROID_CONTROL_AE_MODE_ON);
		const uint8_t flashMode = resultMetadata->getEntry(ANDROID_FLASH_MODE, &entry) ?
			*entry.data.u8 : static_cast<uint8_t>(ANDROID_FLASH_MODE_OFF);
		if (aeMode == ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH ||
		    aeMode == ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE) {
			flash |= Exif::ModeAuto;
			if (aeMode == ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE)
				flash |= Exif::RedEye;
		} else if (aeMode == ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH ||
			   flashMode == ANDROID_FLASH_MODE_SINGLE ||
			   flashMode == ANDROID_FLASH_MODE_TORCH) {
			flash |= Exif::ModeCompulsoryFiring;
		} else {
			flash |= Exif::ModeCompulsorySuppression;
		}
	}
	exif.setFlash(static_cast<Exif::Flash>(flash));
 return exif.value;
}
int main(){
 assert(tag(ANDROID_FLASH_STATE_UNAVAILABLE,ANDROID_CONTROL_AE_MODE_ON,ANDROID_FLASH_MODE_OFF)==0x20);
 assert(tag(ANDROID_FLASH_STATE_READY,ANDROID_CONTROL_AE_MODE_ON,ANDROID_FLASH_MODE_OFF)==0x10);
 assert(tag(ANDROID_FLASH_STATE_FIRED,ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH,ANDROID_FLASH_MODE_SINGLE)==0x09);
 assert(tag(ANDROID_FLASH_STATE_READY,ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH,ANDROID_FLASH_MODE_SINGLE)==0x08);
 assert(tag(ANDROID_FLASH_STATE_FIRED,ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH,ANDROID_FLASH_MODE_SINGLE)==0x19);
 assert(tag(ANDROID_FLASH_STATE_READY,ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH,ANDROID_FLASH_MODE_OFF)==0x18);
 assert(tag(ANDROID_FLASH_STATE_FIRED,ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE,ANDROID_FLASH_MODE_SINGLE)==0x59);
 assert(tag(ANDROID_FLASH_STATE_PARTIAL,ANDROID_CONTROL_AE_MODE_ON,ANDROID_FLASH_MODE_TORCH)==0x09);
 assert(tag(ANDROID_FLASH_STATE_UNAVAILABLE,ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH,ANDROID_FLASH_MODE_SINGLE)==0x20);
 puts("EXIF production flash mapping: nine actual-state/mode cases passed");
}
