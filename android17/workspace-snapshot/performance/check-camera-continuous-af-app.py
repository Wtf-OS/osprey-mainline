from pathlib import Path
import subprocess
import tempfile

perf = Path(__file__).resolve().parent
source = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java').read_text()

def method(signature):
    a = source.index(signature)
    start = source.index('{', a)
    depth, b = 1, start + 1
    while depth:
        depth += (source[b] == '{') - (source[b] == '}')
        b += 1
    return source[a:b]

methods = '\n'.join(method(signature) for signature in [
    '    private static int preferredAfMode(', '    private void cancelAfCaptureWait(',
    '    private boolean sendAfTrigger(', '    public void takePicture(',
    '    private void takePictureOnHandler(', '    private void autofocusStateChangeDispatcher(',
    '    private void restorePreview(', '    public void triggerFocusAndMeterAtPoint(',
    '    private void sendAutoFocusTriggerCaptureRequest(', '    private void resumeContinuousAFAfterDelay('])
return_callback = method('    private final Runnable mReturnToContinuousAFRunnable') + ';'
a = source.index('                    if (request == mAfCaptureRequest)')
b = source.index('                    // This checks', a)
frame = source[a:b]
code = r'''
import java.util.*;
public class ContinuousAfAppCheck {
 static class CameraMetadata {
  static final int CONTROL_AF_MODE_OFF=0,CONTROL_AF_MODE_AUTO=1,CONTROL_AF_MODE_CONTINUOUS_PICTURE=4;
  static final int CONTROL_AF_TRIGGER_IDLE=0,CONTROL_AF_TRIGGER_START=1,CONTROL_AF_TRIGGER_CANCEL=2,CONTROL_MODE_AUTO=1;
 }
 static class Key<T>{T value;Key(T v){value=v;}}
 static class CameraCharacteristics {
  static final Key<int[]>CONTROL_AF_AVAILABLE_MODES=new Key<>(null);
  static final Key<Integer>SENSOR_ORIENTATION=new Key<>(90);
  int[]modes;CameraCharacteristics(int...m){modes=m;}
  @SuppressWarnings("unchecked") <T>T get(Key<T>k){return k==CONTROL_AF_AVAILABLE_MODES?(T)modes:k.value;}
 }
 static class Handler {
  List<Runnable>posted=new ArrayList<>(),timers=new ArrayList<>();
  void post(Runnable r){posted.add(r);}void postDelayed(Runnable r,int delay){timers.add(r);}
  void removeCallbacks(Runnable r){posted.removeIf(x->x==r);timers.removeIf(x->x==r);}
  void runPosted(){while(!posted.isEmpty())posted.remove(0).run();}
  void runTimers(){List<Runnable>copy=new ArrayList<>(timers);timers.clear();for(Runnable r:copy)r.run();}
 }
 static class CameraAccessException extends Exception {}
 static class CaptureRequest extends CameraMetadata {
  static final Object CONTROL_AF_TRIGGER=new Object(),CONTROL_AF_MODE=new Object(),CONTROL_MODE=new Object();
  Map<Object,Object>values=new HashMap<>();Object tag;
  static class Builder {
   CaptureRequest request=new CaptureRequest();
   void addTarget(Object s){if(s==null)throw new IllegalArgumentException();}
   void set(Object key,Object value){request.values.put(key,value);}void setTag(Object t){request.tag=t;}
   CaptureRequest build(){return request;}
  }
 }
 static class CameraDevice {
  static final int TEMPLATE_PREVIEW=1;boolean fail;
  CaptureRequest.Builder createCaptureRequest(int type)throws CameraAccessException {if(fail)throw new CameraAccessException();return new CaptureRequest.Builder();}
 }
 static class Session {
  List<CaptureRequest>requests=new ArrayList<>();boolean fail;
  void capture(CaptureRequest r,Object callback,Handler h)throws CameraAccessException {if(fail)throw new CameraAccessException();requests.add(r);}
 }
 enum AutoFocusState{INACTIVE,PASSIVE_SCAN,PASSIVE_FOCUSED,ACTIVE_SCAN,ACTIVE_FOCUSED,ACTIVE_UNFOCUSED,PASSIVE_UNFOCUSED}
 static class AutoFocusHelper {
  static AutoFocusState stateFromCamera2State(int state){return AutoFocusState.values()[state];}
  static MeteringRectangle[]aeRegionsForNormalizedCoord(float x,float y,Object crop,int rotation){return new MeteringRectangle[]{new MeteringRectangle()};}
  static MeteringRectangle[]afRegionsForNormalizedCoord(float x,float y,Object crop,int rotation){return new MeteringRectangle[]{new MeteringRectangle()};}
 }
 static class CaptureResult {
  static final Object CONTROL_AF_STATE=new Object();long number;Integer state;
  CaptureResult(long n,int s){number=n;state=s;}long getFrameNumber(){return number;}Integer get(Object k){return state;}
 }
 interface FocusListener{void onFocusStatusUpdate(AutoFocusState state,long number);}
 static class PictureCallback{int failed;void onPictureTakingFailed(){failed++;}}
 static class PhotoCaptureParameters{PictureCallback callback=new PictureCallback();}
 static class CaptureSession{}
 static class MeteringRectangle{}
 enum RequestTag{TAP_TO_FOCUS}
 static class SystemClock{static long uptimeMillis(){return 0;}}
 static class Log{static void e(Object tag,String s,Exception e){}static void v(Object tag,String s){}}
 static class Camera extends CameraMetadata {
  static final Object TAG=new Object();static final int FOCUS_HOLD_MILLIS=3000;
  static final MeteringRectangle[]ZERO_WEIGHT_3A_REGION=new MeteringRectangle[0];
  final int mDefaultAFMode;int mControlAFMode;boolean mWaitForAfLock;CaptureRequest mAfCaptureRequest;
  long mAfCaptureFrameNumber=Long.MAX_VALUE;Runnable mAfCaptureTimeout;
  boolean mCaptureBusy,mIsClosed,mStillSession,mTakePictureWhenLensIsStopped;
  Runnable mTakePictureRunnable;PictureCallback mLastPictureCallback;long mTakePictureStartMillis,mLastControlAfStateFrameNumber=-1;
  AutoFocusState mLastResultAFState=AutoFocusState.INACTIVE;FocusListener mFocusStateListener;
  final Handler mCameraHandler=new Handler();final CameraDevice mDevice=new CameraDevice();Session mCaptureSession=new Session();
  Object mPreviewSurface=new Object(),mCaptureCallback=new Object(),mPreviewReadyCallback=new Object(),mCropRegion=new Object();
  CameraCharacteristics mCharacteristics;
  MeteringRectangle[]mAFRegions=ZERO_WEIGHT_3A_REGION,mAERegions=ZERO_WEIGHT_3A_REGION;
  int photos,setups,repeating;Camera(int...modes){mCharacteristics=new CameraCharacteristics(modes);mDefaultAFMode=preferredAfMode(mCharacteristics);mControlAFMode=mDefaultAFMode;}
  void broadcastReadyState(boolean ready){}
  void takePictureNow(PhotoCaptureParameters p,CaptureSession s){photos++;}
  void setupAsync(Object surface,Object callback){setups++;mCaptureBusy=false;}
  boolean repeatingPreview(Object tag){if(mStillSession)throw new AssertionError("preview during JPEG session");repeating++;return true;}
  void addBaselineCaptureKeysToRequest(CaptureRequest.Builder b){b.set(CaptureRequest.CONTROL_AF_MODE,mControlAFMode);}
''' + return_callback + methods + r'''
  void frame(CaptureRequest request,long number,int state){CaptureResult result=new CaptureResult(number,state);
''' + frame + r'''
  }
 }
 public static void main(String[]args){
  assert new Camera(0,1,4).mDefaultAFMode==4;
  assert new Camera(0,1).mDefaultAFMode==1;
  assert new Camera(0).mDefaultAFMode==0;
  assert new Camera().mDefaultAFMode==0;
  {Camera c=new Camera(0,1,4);PhotoCaptureParameters p=new PhotoCaptureParameters();c.takePicture(p,new CaptureSession());assert !c.mCaptureBusy;c.mCameraHandler.runPosted();assert c.mCaptureBusy&&c.photos==0;
   CaptureRequest lock=c.mAfCaptureRequest;assert lock!=null;
   c.frame(new CaptureRequest(),1,4);c.mCameraHandler.runPosted();assert c.photos==0;
   c.frame(lock,2,1);c.mCameraHandler.runPosted();assert c.photos==0;
   c.frame(new CaptureRequest(),3,4);c.mCameraHandler.runPosted();assert c.photos==1&&!c.mWaitForAfLock;
   c.mCameraHandler.runTimers();assert p.callback.failed==0&&c.photos==1;
  }
  {Camera c=new Camera(0,1,4);PhotoCaptureParameters p=new PhotoCaptureParameters();c.takePicture(p,new CaptureSession());c.mCameraHandler.runPosted();c.mCameraHandler.runTimers();assert p.callback.failed==1&&c.photos==0&&c.setups==1&&!c.mWaitForAfLock;}
  {Camera c=new Camera(0);PhotoCaptureParameters p=new PhotoCaptureParameters();c.takePicture(p,new CaptureSession());c.mCameraHandler.runPosted();assert c.photos==1&&c.mCaptureSession.requests.isEmpty();}
  {Camera c=new Camera(0,1);PhotoCaptureParameters p=new PhotoCaptureParameters();c.takePicture(p,new CaptureSession());c.mCameraHandler.runPosted();c.frame(c.mAfCaptureRequest,1,5);c.mCameraHandler.runPosted();assert c.photos==1;}
  {Camera c=new Camera(0,1,4);c.mDevice.fail=true;PhotoCaptureParameters p=new PhotoCaptureParameters();c.takePicture(p,new CaptureSession());c.mCameraHandler.runPosted();assert p.callback.failed==1&&c.setups==1&&!c.mWaitForAfLock;}
  {Camera c=new Camera(0,1,4);c.mCaptureBusy=true;c.mStillSession=true;c.triggerFocusAndMeterAtPoint(.5f,.5f);c.mCameraHandler.runPosted();c.mReturnToContinuousAFRunnable.run();assert c.mCaptureSession.requests.isEmpty()&&c.repeating==0;}
  {Camera c=new Camera(0,1,4);c.triggerFocusAndMeterAtPoint(.5f,.5f);c.mCameraHandler.runPosted();assert c.mCaptureSession.requests.size()==2;assert c.mCaptureSession.requests.get(0).values.get(CaptureRequest.CONTROL_AF_TRIGGER).equals(2);assert c.mCaptureSession.requests.get(1).values.get(CaptureRequest.CONTROL_AF_TRIGGER).equals(1);assert c.repeating==1;}
  {Camera c=new Camera(0,1,4);c.mCaptureBusy=true;c.takePicture(new PhotoCaptureParameters(),new CaptureSession());c.mCameraHandler.runPosted();assert c.mCaptureSession.requests.isEmpty();}
  {Camera c=new Camera(0,1,4);c.mIsClosed=true;c.takePicture(new PhotoCaptureParameters(),new CaptureSession());c.mCameraHandler.runPosted();assert c.mCaptureSession.requests.isEmpty();}
  System.out.println("Production Camera2 CAF: mode selection, capture frame fence, timeout/failure, fixed-focus, tap serialization and JPEG-session guards passed");
 }
}
'''
with tempfile.TemporaryDirectory() as directory:
    jdk = Path('/home/debian/osprey-port/lineage/prebuilts/jdk/jdk21/linux-x86/bin')
    java = Path(directory)/'ContinuousAfAppCheck.java'
    java.write_text(code)
    subprocess.run([str(jdk/'javac'),'-d',directory,str(java)],check=True)
    subprocess.run([str(jdk/'java'),'-ea','-cp',directory,'ContinuousAfAppCheck'],check=True)
