"""Test the actual shared failure handler against duplicate/stale callback order."""
from pathlib import Path
import subprocess
import tempfile

base=Path('/home/debian/osprey-port/lineage')
source=(base/'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java').read_text()
def method(start):
    begin=source.index(start);opening=source.index('{',begin);depth=1;end=opening+1
    while depth:
        depth += (source[end]=='{')-(source[end]=='}');end+=1
    return source[begin:end]
failure=method('private void failCapture(')
buffer_lost=method('public void onCaptureBufferLost(')
capture_failed=method('public void onCaptureFailed(').replace('android.hardware.camera2.CaptureFailure','CaptureFailure')
assert 'mCaptureQueue.getFirst().request != request' in source[source.index('public void onCaptureCompleted('):source.index('/** The characteristics')]
code=r'''
import java.util.LinkedList;
public class Check {
 enum RequestTag { CAPTURE, PREVIEW }
 static class CaptureRequest { final RequestTag tag; CaptureRequest(RequestTag t){tag=t;} Object getTag(){return tag;} }
 static class Surface {}
 static class CameraCaptureSession {}
 static class CaptureFailure {}
 static class Image { int closes; void close(){closes++;} }
 static class Callback { int failures; void onPictureTakingFailed(){failures++;} }
 static class Parameters { Callback callback=new Callback(); }
 static class Session { int cancellations; void cancel(){cancellations++;} }
 static class InFlightCapture { Session session=new Session(); CaptureRequest request; Image image; Parameters parameters=new Parameters(); InFlightCapture(CaptureRequest r){request=r;} }
 static class Reader { Surface surface=new Surface(); Surface getSurface(){return surface;} }
 Reader mCaptureImageReader=new Reader();
 LinkedList<InFlightCapture> mCaptureQueue=new LinkedList<>();
 int restores;
 void restorePreview(){restores++;}
''' + failure+buffer_lost+capture_failed+r'''
 public static void main(String[] args) {
   Check c=new Check(); CaptureRequest first=new CaptureRequest(RequestTag.CAPTURE);
   InFlightCapture capture=new InFlightCapture(first);capture.image=new Image();c.mCaptureQueue.add(capture);
   c.onCaptureBufferLost(null,first,new Surface(),1);assert c.mCaptureQueue.size()==1;
   c.onCaptureBufferLost(null,first,c.mCaptureImageReader.getSurface(),1);
   assert capture.session.cancellations==1 && capture.image.closes==1 && capture.parameters.callback.failures==1 && c.restores==1;
   c.onCaptureFailed(null,first,null);assert c.restores==1 && capture.session.cancellations==1;
   CaptureRequest next=new CaptureRequest(RequestTag.CAPTURE);c.mCaptureQueue.add(new InFlightCapture(next));
   c.onCaptureBufferLost(null,first,c.mCaptureImageReader.getSurface(),1);assert c.mCaptureQueue.getFirst().request==next;
   c.onCaptureFailed(null,new CaptureRequest(RequestTag.PREVIEW),null);assert c.mCaptureQueue.size()==1;
   c.onCaptureFailed(null,next,null);assert c.mCaptureQueue.isEmpty() && c.restores==2;
   c.onCaptureBufferLost(null,next,c.mCaptureImageReader.getSurface(),2);assert c.restores==2;
   System.out.println("Actual buffer-lost/failure methods passed: exact request, surface, close-once, stale and duplicate callbacks");
 }
}
'''
jdk=base/'prebuilts/jdk/jdk21/linux-x86/bin'
with tempfile.TemporaryDirectory() as temp:
    cpp=Path(temp)/'Check.java';cpp.write_text(code)
    subprocess.run([str(jdk/'javac'),str(cpp)],check=True)
    subprocess.run([str(jdk/'java'),'-ea','-cp',temp,'Check'],check=True)
