"""Exercise the actual shared notification method and persisted-file ordering."""
from pathlib import Path
import subprocess

base = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2')
perf = Path(__file__).resolve().parent
source = (base/'src/com/android/camera/util/CameraUtil.java').read_text()
start = source.index('    public static void broadcastNewPicture(')
method = source[start:source.index('\n    }', start)+6]
capture = (base/'src/com/android/camera/CaptureModule.java').read_text()
start = capture.index('    public void onPictureSaved(')
saved_callback = capture[start:capture.index('\n    }', start)+6]
placeholder = (base/'src/com/android/camera/session/PlaceholderManager.java').read_text()
start = placeholder.index('finishPlaceholder(')
body = placeholder[start:placeholder.index('\n    }', start)]
assert body.index('Storage.instance().updateImage(') < body.index('CameraUtil.broadcastNewPicture(')
storage = (base/'src/com/android/camera/Storage.java').read_text()
start = storage.index('    private void writeJpeg(')
body = storage[start:storage.index('\n    private void writeBitmap(', start)]
assert body.index('try (OutputStream') < body.index('values.put(Media.IS_PENDING, 0)') < body.index('resolver.update(')
assert 'DEFER_SCAN' not in body
code = r'''
import java.util.*;
import java.util.concurrent.*;
class SaveNotifyCheck {
 static final Object TAG=new Object();static final String ACTION_NEW_PICTURE="android.hardware.action.NEW_PICTURE";
 static class ContentResolver {static final String SCHEME_CONTENT="content";}
 static class Uri {String scheme;Uri(String s){scheme=s;}String getScheme(){return scheme;}}
 static class Intent {static final int FLAG_RECEIVER_REGISTERED_ONLY=0x40000000;String action;Uri uri;int flags;Intent(String a,Uri u){action=a;uri=u;}Intent addFlags(int f){flags|=f;return this;}}
 static class Context {Context application=this;boolean deny;int calls;List<Intent> sent=new ArrayList<>();Context getApplicationContext(){return application;}void sendBroadcast(Intent i){++calls;if(deny)throw new SecurityException();sent.add(i);}}
 static class Build {static class VERSION {static int SDK_INT=37;}static class VERSION_CODES {static final int O=26;}}
 static class Queue implements Executor {boolean reject;List<Runnable> pending=new ArrayList<>();public void execute(Runnable r){if(reject)throw new RejectedExecutionException();pending.add(r);}void drain(){for(Runnable r:pending)r.run();pending.clear();}}
 static class AsyncTask {static final Queue THREAD_POOL_EXECUTOR=new Queue();}
 static class Log {static int warnings;static void w(Object tag,String text,Throwable error){++warnings;}}
''' + method + r'''
 static class AppController {List<Uri> media=new ArrayList<>();void notifyNewMedia(Uri uri){assert uri!=null;media.add(uri);}}
 static class SavedCallback {AppController mAppController=new AppController();int failures;void onPictureTakingFailed(){++failures;}
''' + saved_callback + r'''
 }
 public static void main(String[] args){
  for(String scheme:new String[]{null,"camera_session","file"}){Context c=new Context();broadcastNewPicture(c,new Uri(scheme));assert c.calls==0&&AsyncTask.THREAD_POOL_EXECUTOR.pending.isEmpty();}
  broadcastNewPicture(null,new Uri("content"));broadcastNewPicture(new Context(),null);assert AsyncTask.THREAD_POOL_EXECUTOR.pending.isEmpty();
  for(int sdk:new int[]{25,26,37}){
   Build.VERSION.SDK_INT=sdk;Context activity=new Context(),app=new Context();activity.application=app;Uri uri=new Uri("content");
   broadcastNewPicture(activity,uri);assert app.calls==0&&activity.calls==0&&AsyncTask.THREAD_POOL_EXECUTOR.pending.size()==1;
   AsyncTask.THREAD_POOL_EXECUTOR.drain();assert app.sent.size()==2&&activity.calls==0;
   assert app.sent.get(0).action.equals(ACTION_NEW_PICTURE)&&app.sent.get(0).uri==uri;
   assert app.sent.get(0).flags==(sdk>=26?Intent.FLAG_RECEIVER_REGISTERED_ONLY:0);
   assert app.sent.get(1).action.equals("com.android.camera.NEW_PICTURE")&&app.sent.get(1).uri==uri&&app.sent.get(1).flags==0;
  }
  AsyncTask.THREAD_POOL_EXECUTOR.reject=true;Context c=new Context();c.application=null;broadcastNewPicture(c,new Uri("content"));assert c.sent.size()==2;assert AsyncTask.THREAD_POOL_EXECUTOR.pending.isEmpty();AsyncTask.THREAD_POOL_EXECUTOR.reject=false;
  c=new Context();c.deny=true;broadcastNewPicture(c,new Uri("content"));AsyncTask.THREAD_POOL_EXECUTOR.drain();assert Log.warnings==1&&c.calls==1;
  SavedCallback callback=new SavedCallback();callback.onPictureSaved(null);assert callback.failures==1&&callback.mAppController.media.isEmpty();Uri saved=new Uri("content");callback.onPictureSaved(saved);assert callback.failures==1&&callback.mAppController.media.size()==1&&callback.mAppController.media.get(0)==saved;
  System.out.println("Production notifications: private/null URI guard, application context, async dispatch, both actions, SDK flags, rejection/security handling and publish-before-signal ordering passed");
 }
}
'''
java = perf/'SaveNotifyCheck.java'
java.write_text(code)
jdk = Path('/home/debian/osprey-port/lineage/prebuilts/jdk/jdk21/linux-x86/bin')
subprocess.run([str(jdk/'javac'), '-d', '/tmp', str(java)], check=True)
subprocess.run([str(jdk/'java'), '-ea', '-cp', '/tmp', 'SaveNotifyCheck'], check=True)
