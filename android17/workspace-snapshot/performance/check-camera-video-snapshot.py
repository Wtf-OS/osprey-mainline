"""Exercise production snapshot completion and logical BLOB bounds."""
from pathlib import Path
import subprocess

perf = Path(__file__).resolve().parent
root = Path('/home/debian/osprey-port')
source = (root/'lineage/packages/apps/Camera2/src/com/android/camera/VideoModule.java').read_text()
start = source.index('    private void finishVideoSnapshot()')
end = source.index('    private void storeImage(', start)
methods = source[start:end]
pause = source[source.index('    public void pause()'):source.index('    public void destroy()')]
assert pause.index('finishVideoSnapshot();') < pause.index('onStopVideoRecording();')
capture = source[source.index('    private void takeASnapshot()'):source.index('     private void updateAutoFocusMoveCallback()')]
assert capture.index('mSnapshotInProgress = true;') < capture.index('mCameraDevice.takePicture(')
assert 'postDelayed(mVideoSnapshotCallback, 5000)' in capture
stop = source[source.index('    private boolean stopVideoRecording()'):source.index('    private static String millisecondToTimeString(')]
assert stop.index('mStopAfterSnapshot = true;') < stop.index('return true;')
code = '''
class VideoSnapshotCheck {
 static Object TAG=new Object();
 static class Location {}
 static class CameraProxy {}
 interface CameraPictureCallback {void onPictureTaken(byte[] data, CameraProxy camera);}
 static class Log {static void i(Object t,String s){} static void w(Object t,String s){}}
 static class Handler {int removed; void removeCallbacks(Runnable r){removed++;}}
 Handler mHandler=new Handler(); boolean mSnapshotInProgress,mStopAfterSnapshot,mMediaRecorderRecording; JpegPictureCallback mVideoSnapshotCallback;
 int saved,stops; boolean enabled;
 void onStopVideoRecording(){assert !mSnapshotInProgress&&!mStopAfterSnapshot;mMediaRecorderRecording=false;stops++;}
 void showVideoSnapshotUI(boolean value){enabled=value;}
 void storeImage(byte[] data,Location loc){saved++;}
''' + methods + '''
 JpegPictureCallback begin(){mSnapshotInProgress=true;enabled=true;return mVideoSnapshotCallback=new JpegPictureCallback(null);}
 public static void main(String[] args){
  VideoSnapshotCheck v=new VideoSnapshotCheck();
  JpegPictureCallback a=v.begin(); a.onPictureTaken(new byte[]{1},null);
  assert !v.mSnapshotInProgress&&!v.enabled&&v.mVideoSnapshotCallback==null&&v.saved==1;
  a=v.begin(); a.run(); assert !v.mSnapshotInProgress&&!v.enabled;
  JpegPictureCallback b=v.begin();a.run();assert v.mVideoSnapshotCallback==b&&v.mSnapshotInProgress;
  a.onPictureTaken(new byte[]{1},null);assert v.mVideoSnapshotCallback==b&&v.mSnapshotInProgress&&v.saved==2;
  b.onPictureTaken(null,null);assert !v.mSnapshotInProgress&&!v.enabled&&v.saved==2;
  b=v.begin();v.finishVideoSnapshot();b.run();assert !v.mSnapshotInProgress&&!v.enabled;
  b.onPictureTaken(new byte[0],null);assert v.saved==2;
  b=v.begin();v.mMediaRecorderRecording=true;v.mStopAfterSnapshot=true;b.onPictureTaken(new byte[]{1},null);
  assert v.stops==1&&!v.mMediaRecorderRecording&&!v.mStopAfterSnapshot&&v.saved==3;
  b=v.begin();v.mMediaRecorderRecording=true;v.mStopAfterSnapshot=true;b.run();
  assert v.stops==2&&!v.mMediaRecorderRecording&&!v.mStopAfterSnapshot;
  v.finishVideoSnapshot();assert v.stops==2;
  System.out.println("Snapshot: success, timeout, null/empty JPEG, stale callback and lifecycle cleanup passed");
 }
}
'''
java = perf/'VideoSnapshotCheck.java'
java.write_text(code)
jdk = root/'lineage/prebuilts/jdk/jdk21/linux-x86/bin'
subprocess.run([str(jdk/'javac'), '-d', '/tmp', str(java)], check=True)
subprocess.run([str(jdk/'java'), '-ea', '-cp', '/tmp', 'VideoSnapshotCheck'], check=True)
source = (root/'libcamera-osprey/src/android/mm/generic_camera_buffer.cpp').read_text()
start = source.index('size_t CameraBuffer::Private::jpegBufferSize(')
body = source[start:source.index('\n}',start)+2]
cpp = '''
#include <algorithm>
#include <cassert>
#include <cstddef>
#include <vector>
#define ASSERT assert
class CameraBuffer {public: class Private {public:
 long bufferLength_=4096;struct Plane {size_t size;};std::vector<Plane> planeInfo_;
 size_t jpegBufferSize(size_t maxJpegBufferSize) const;
};};
''' + body + '''
int main(){CameraBuffer::Private b;assert(b.jpegBufferSize(8192)==0);
 b.planeInfo_.push_back({4000});assert(b.jpegBufferSize(8192)==4000);
 assert(b.jpegBufferSize(3000)==3000);assert(b.jpegBufferSize(0)==0);}
'''
cpp_path = perf/'VideoSnapshotBlobCheck.cpp'
cpp_path.write_text(cpp)
subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', str(cpp_path), '-o', '/tmp/video-snapshot-blob-check'], check=True)
subprocess.run(['/tmp/video-snapshot-blob-check'], check=True)
print('BLOB: mapped plane, allocation padding, metadata cap and empty plane passed')
