"""Check actual proxy getter and recorder preflight/recovery with small Java stubs."""
from pathlib import Path
import subprocess
import tempfile

root=Path('/home/debian/osprey-port/lineage')
agent=(root/'frameworks/ex/camera2/portability/src/com/android/ex/camera2/portability/AndroidCameraAgentImpl.java').read_text()
video=(root/'packages/apps/Camera2/src/com/android/camera/VideoModule.java').read_text()
start=agent.index('        public android.hardware.Camera getCamera()')
getter=agent[start:agent.index('\n        }',start)+10]
start=video.index('    private void initializeRecorder()')
prefix=video[start:video.index('        Intent intent =',start)]
assert video.index('mCameraDevice.unlock();',start)<video.index('mContentResolver.insert(',start)
assert video.index('Camera camera = mCameraDevice.getCamera();',start)<video.index('mMediaRecorder = new MediaRecorder();',start)
start=video.index('                    if (mMediaRecorder == null) {',video.index('private void startVideoRecording()'))
recovery=video[start:video.index('\n                    }',start)+22]
code='''
import android.hardware.Camera;
class VideoProxyCheck {
 static class CameraHandler {Camera mCamera;}
 static class State {boolean invalid; boolean isInvalid(){return invalid;}}
 static class Log {static void i(String a,String b){}static void w(String a,String b){}static void e(String a,String b){}}
 static final String TAG="check";
 final CameraHandler mCameraHandler=new CameraHandler();
 final State state=new State();
 class Proxy {
  final Camera mCamera; int unlocks; boolean releaseOnUnlock;
  Proxy(Camera camera){mCamera=camera;}
  State getCameraState(){return state;}
  void unlock(){unlocks++;if(releaseOnUnlock)mCameraHandler.mCamera=null;}
'''+getter+'''
 }
 Proxy mCameraDevice; int prepared,closed,requested,mCameraId=1;
 Object mMediaRecorder;
 static class UI {
  boolean swiping,focus,options,suppressed=true;
  void setSwipingEnabled(boolean x){swiping=x;}
  void showPassiveFocusIndicator(){focus=true;}
  void enableModeOptions(){options=true;}
  void setShouldSuppressCaptureIndicator(boolean x){suppressed=x;}
 }
 UI mUI=new UI();
 class Controller {UI getCameraAppUI(){return mUI;}}
 Controller mAppController=new Controller();
 void closeCamera(){closed++;mCameraDevice=null;}
 void requestCamera(int id){assert id==1;requested++;}
'''+prefix+''' prepared++;}
 void failed(){'''+recovery+'''}
 public static void main(String[] args){
  VideoProxyCheck t=new VideoProxyCheck();
  Camera old=new Camera(),current=new Camera();
  t.mCameraHandler.mCamera=old;t.mCameraDevice=t.new Proxy(old);
  assert t.mCameraDevice.getCamera()==old;
  t.initializeRecorder();assert t.prepared==1 && t.mCameraDevice.unlocks==1;
  t.prepared=0;t.mCameraHandler.mCamera=null;
  assert t.mCameraDevice.getCamera()==null;
  t.initializeRecorder();assert t.prepared==0 && t.mCameraDevice.unlocks==1;
  t.mCameraHandler.mCamera=current;
  assert t.mCameraDevice.getCamera()==null;
  t.initializeRecorder();assert t.prepared==0 && t.mCameraDevice.unlocks==1;
  t.mCameraDevice=t.new Proxy(current);assert t.mCameraDevice.getCamera()==current;
  t.state.invalid=true;t.initializeRecorder();assert t.prepared==0 && t.mCameraDevice.unlocks==0;
  t.state.invalid=false;t.mCameraDevice.releaseOnUnlock=true;
  t.initializeRecorder();assert t.prepared==0 && t.mCameraDevice.unlocks==1;
  t.failed();assert t.closed==1 && t.requested==1;
  assert t.mUI.swiping && t.mUI.focus && t.mUI.options && !t.mUI.suppressed;
  System.out.println("Stale camera proxy: current/closed/reopened/invalid, release on unlock, preflight and UI/reopen recovery passed");
 }
}
'''
jdk=root/'prebuilts/jdk/jdk21/linux-x86/bin'
with tempfile.TemporaryDirectory() as directory:
    d=Path(directory)
    stub=d/'android/hardware/Camera.java'
    stub.parent.mkdir(parents=True)
    stub.write_text('package android.hardware; public class Camera {}')
    file=d/'VideoProxyCheck.java';file.write_text(code)
    subprocess.run([str(jdk/'javac'),'-d',directory,str(stub),str(file)],check=True)
    subprocess.run([str(jdk/'java'),'-ea','-cp',directory,'VideoProxyCheck'],check=True)
