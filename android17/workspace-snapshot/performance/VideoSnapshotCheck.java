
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
    private void finishVideoSnapshot() {
        if (mVideoSnapshotCallback != null) {
            mHandler.removeCallbacks(mVideoSnapshotCallback);
            mVideoSnapshotCallback = null;
        }
        mSnapshotInProgress = false;
        showVideoSnapshotUI(false);
        boolean stopRecording = mStopAfterSnapshot;
        mStopAfterSnapshot = false;
        if (stopRecording && mMediaRecorderRecording) {
            onStopVideoRecording();
        }
    }

    private final class JpegPictureCallback implements CameraPictureCallback, Runnable {
        Location mLocation;

        public JpegPictureCallback(Location loc) {
            mLocation = loc;
        }

        @Override
        public void run() {
            if (mVideoSnapshotCallback == this) {
                Log.w(TAG, "Video snapshot timed out; restoring recording controls");
                finishVideoSnapshot();
            }
        }

        @Override
        public void onPictureTaken(byte [] jpegData, CameraProxy camera) {
            Log.i(TAG, "Video snapshot taken.");
            if (mVideoSnapshotCallback == this) {
                finishVideoSnapshot();
            }
            if (jpegData != null && jpegData.length != 0) {
                storeImage(jpegData, mLocation);
            }
        }
    }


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
