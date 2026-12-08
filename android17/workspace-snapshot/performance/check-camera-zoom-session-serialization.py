from pathlib import Path
import subprocess
root=Path('/home/debian/osprey-port/lineage')
perf=Path(__file__).resolve().parent
p=root/'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java'
def method(text):
 a=text.index('    public void setZoom(float zoom) {');b=text.index('\n    @Override',a)
 return text[a:b]
new=method(p.read_text());old=method((perf/'OneCameraImpl-before-zoom-serialization.java').read_text())
prefix='''import java.util.ArrayDeque;
class ZoomSessionCheck {
 static class Handler {ArrayDeque<Runnable> q=new ArrayDeque<>();void post(Runnable r){q.add(r);}void drain(){while(!q.isEmpty())q.remove().run();}}
 Handler mCameraHandler=new Handler();boolean mIsClosed,mCaptureBusy,mStillSession;Object mCaptureSession=new Object();float mZoomValue=1,mCropRegion=1;int calls;
 float cropRegionForZoom(float zoom){return zoom;}
 boolean repeatingPreview(Object tag){if(mIsClosed||mCaptureBusy||mStillSession||mCaptureSession==null)throw new AssertionError("preview requested in invalid session");calls++;return true;}
'''
tests='''
 public static void main(String[] args){
  if(args.length>0){ZoomSessionCheck busy=new ZoomSessionCheck();busy.mStillSession=true;busy.setZoom(2);busy.mCameraHandler.drain();return;}
  ZoomSessionCheck c=new ZoomSessionCheck();c.setZoom(2);assert c.calls==0;c.mCameraHandler.drain();assert c.calls==1&&c.mZoomValue==2&&c.mCropRegion==2;
  c.mCaptureBusy=true;c.setZoom(3);c.mCameraHandler.drain();assert c.calls==1&&c.mZoomValue==3;
  c.mCaptureBusy=false;c.mStillSession=true;c.setZoom(4);c.mCameraHandler.drain();assert c.calls==1&&c.mZoomValue==4;
  c.mStillSession=false;c.mCaptureSession=null;c.setZoom(2);c.mCameraHandler.drain();assert c.calls==1&&c.mZoomValue==2;
  c.mCaptureSession=new Object();c.setZoom(3);c.mIsClosed=true;c.mCameraHandler.drain();assert c.calls==1&&c.mZoomValue==2;
  c.mIsClosed=false;c.setZoom(1);c.setZoom(4);c.mCameraHandler.drain();assert c.calls==3&&c.mZoomValue==4&&c.mCropRegion==4;
  System.out.println("Actual setZoom method: normal, busy, JPEG-only, no session, queued close and latest zoom passed");
 }
}
'''
folder=Path('/tmp/camera-zoom-session-check');folder.mkdir(exist_ok=True)
java=root/'prebuilts/jdk/jdk21/linux-x86/bin'
for label,body in [('new',new),('old',old)]:
 source=folder/'ZoomSessionCheck.java';source.write_text(prefix+body+tests)
 subprocess.run([str(java/'javac'),str(source)],check=True)
 r=subprocess.run([str(java/'java'),'-ea','-cp',str(folder),'ZoomSessionCheck',*(['busy'] if label=='old' else [])],capture_output=True,text=True)
 if label=='new':
  print(r.stdout,r.stderr);assert r.returncode==0
 else:
  assert r.returncode!=0 and 'preview requested in invalid session' in r.stderr,r
  print('Old setZoom fails regression as expected.')
(perf/'ZoomSessionCheck.java').write_text(prefix+new+tests)
assert 'mCropRegion = cropRegionForZoom(mZoomValue);\n                    boolean success = repeatingPreview(null);' in p.read_text()
