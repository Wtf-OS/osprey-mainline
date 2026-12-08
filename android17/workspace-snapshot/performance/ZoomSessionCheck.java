import java.util.ArrayDeque;
class ZoomSessionCheck {
 static class Handler {ArrayDeque<Runnable> q=new ArrayDeque<>();void post(Runnable r){q.add(r);}void drain(){while(!q.isEmpty())q.remove().run();}}
 Handler mCameraHandler=new Handler();boolean mIsClosed,mCaptureBusy,mStillSession;Object mCaptureSession=new Object();float mZoomValue=1,mCropRegion=1;int calls;
 float cropRegionForZoom(float zoom){return zoom;}
 boolean repeatingPreview(Object tag){if(mIsClosed||mCaptureBusy||mStillSession||mCaptureSession==null)throw new AssertionError("preview requested in invalid session");calls++;return true;}
    public void setZoom(float zoom) {
        mCameraHandler.post(() -> {
            if (mIsClosed) return;
            mZoomValue = zoom;
            mCropRegion = cropRegionForZoom(zoom);
            // The JPEG-only session has no preview surface; setup applies the latest zoom.
            if (!mCaptureBusy && !mStillSession && mCaptureSession != null) {
                repeatingPreview(null);
            }
        });
    }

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
