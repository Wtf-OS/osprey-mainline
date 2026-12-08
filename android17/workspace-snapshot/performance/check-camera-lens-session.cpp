
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <ctime>
#include <memory>
#include <sstream>
#include <string>
#define LOG(a,b) std::ostringstream()
constexpr int MEDIA_ENT_F_LENS=1;
namespace utils { unsigned hex(unsigned value) { return value; } }
struct MediaEntity { unsigned kind=MEDIA_ENT_F_LENS; unsigned function() const { return kind; } };
static int opens=0, live=0, openError=0, validationError=0, validations=0;
struct V4L2Subdevice {
 bool opened=false;
 explicit V4L2Subdevice(const MediaEntity*){}
 ~V4L2Subdevice(){if(opened)--live;}
 int open(){++opens;if(openError)return openError;opened=true;++live;return 0;}
 bool isOpen() const{return opened;}
 std::string model() const{return "ak7345";}
};
struct CameraLens {
 const MediaEntity *entity_;std::unique_ptr<V4L2Subdevice> subdev_;std::string model_;
 int moves=0, moveError=0;
 explicit CameraLens(const MediaEntity*entity):entity_(entity){}
 int init();void close();bool isOpen() const;
 int setFocusPosition(int){++moves;return moveError;}
 int validateLensDriver(){++validations;return validationError;}
};
void CameraLens::close()
{
	subdev_.reset();
}
bool CameraLens::isOpen() const
{
	return subdev_ && subdev_->isOpen();
}
int CameraLens::init()
{
	if (isOpen())
		return 0;

	if (entity_->function() != MEDIA_ENT_F_LENS) {
		LOG(CameraLens, Error)
			<< "Invalid lens function "
			<< utils::hex(entity_->function());
		return -EINVAL;
	}

	/* Create and open the subdev. */
	subdev_ = std::make_unique<V4L2Subdevice>(entity_);
	int ret = subdev_->open();
	if (ret < 0)
		return ret;

	ret = validateLensDriver();
	if (ret) {
		close();
		return ret;
	}

	model_ = subdev_->model();
	return 0;
}
namespace controls {constexpr int AfStateFocused=2;}
static int fakeClock(clockid_t,timespec *t){t->tv_sec=1;t->tv_nsec=0;return 0;}
#define clock_gettime fakeClock
struct Data {int focusState_=0,focusBestPosition_=192;uint64_t focusCaptureValidAfter_=0;};
void restoreLens(CameraLens *lens,Data *data,bool restoreFocus){
        const bool retainedFocus = restoreFocus && lens->isOpen();
        if (!lens->init() &&
            (retainedFocus || !lens->setFocusPosition(restoreFocus ? data->focusBestPosition_ : 0))) {
            if (restoreFocus) {
                data->focusState_ = controls::AfStateFocused;
                if (!retainedFocus) {
                    timespec now;
                    clock_gettime(CLOCK_MONOTONIC, &now);
                    data->focusCaptureValidAfter_ = uint64_t(now.tv_sec) * 1000000000ULL +
                                                   now.tv_nsec + 150000000ULL;
                }
                LOG(SimplePipeline, Info) << "Osprey restored focus "
                                          << data->focusBestPosition_ << " retained=" << retainedFocus;
            }
        }

}
int main(){
 MediaEntity entity;
 {CameraLens lens(&entity);assert(!lens.isOpen());assert(!lens.init());assert(live==1&&opens==1&&validations==1);
  assert(!lens.init());assert(live==1&&opens==1&&validations==1);
  lens.close();assert(!lens.isOpen()&&live==0);lens.close();assert(live==0);
  assert(!lens.init());assert(opens==2&&live==1);}
 assert(live==0);
 {CameraLens lens(&entity);openError=-EIO;assert(lens.init()==-EIO&&!lens.isOpen()&&live==0);
  openError=0;assert(!lens.init()&&lens.isOpen()&&live==1);}
 assert(live==0);
 {CameraLens lens(&entity);validationError=-EINVAL;assert(lens.init()==-EINVAL&&!lens.isOpen()&&live==0);
  validationError=0;assert(!lens.init()&&lens.isOpen()&&live==1);}
 assert(live==0);
 {entity.kind=0;CameraLens lens(&entity);const int before=opens;assert(lens.init()==-EINVAL&&!lens.isOpen()&&opens==before);}
 assert(live==0);
 entity.kind=MEDIA_ENT_F_LENS;
 {CameraLens lens(&entity);Data data;restoreLens(&lens,&data,true);
  assert(data.focusState_==2&&lens.moves==1&&data.focusCaptureValidAfter_==1150000000);
  data={};restoreLens(&lens,&data,true);
  assert(data.focusState_==2&&lens.moves==1&&data.focusCaptureValidAfter_==0);
  lens.close();data={};restoreLens(&lens,&data,true);
  assert(data.focusState_==2&&lens.moves==2&&data.focusCaptureValidAfter_==1150000000);
  lens.close();lens.moveError=-EIO;data={};restoreLens(&lens,&data,true);
  assert(data.focusState_==0&&data.focusCaptureValidAfter_==0);
  lens.close();openError=-EIO;data={};restoreLens(&lens,&data,true);
  assert(data.focusState_==0&&data.focusCaptureValidAfter_==0);openError=0;
 }
 assert(live==0);
}
