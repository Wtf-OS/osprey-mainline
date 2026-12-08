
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
    public static void broadcastNewPicture(Context context, final Uri uri) {
        if (context == null || uri == null ||
                !ContentResolver.SCHEME_CONTENT.equals(uri.getScheme())) {
            return;
        }
        Context application = context.getApplicationContext();
        final Context sender = application != null ? application : context;
        final Runnable notification = new Runnable() {
            @Override
            public void run() {
                Intent picture = new Intent(ACTION_NEW_PICTURE, uri);
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    picture.addFlags(Intent.FLAG_RECEIVER_REGISTERED_ONLY);
                }
                try {
                    sender.sendBroadcast(picture);
                    // Retain the legacy camera-app signal for existing receivers.
                    sender.sendBroadcast(new Intent("com.android.camera.NEW_PICTURE", uri));
                } catch (SecurityException failure) {
                    Log.w(TAG, "Could not announce the saved picture", failure);
                }
            }
        };
        // The file is already closed and published; external notification need not block saving.
        try {
            AsyncTask.THREAD_POOL_EXECUTOR.execute(notification);
        } catch (RejectedExecutionException busy) {
            notification.run();
        }
    }
 static class AppController {List<Uri> media=new ArrayList<>();void notifyNewMedia(Uri uri){assert uri!=null;media.add(uri);}}
 static class SavedCallback {AppController mAppController=new AppController();int failures;void onPictureTakingFailed(){++failures;}
    public void onPictureSaved(Uri uri) {
        if (uri == null) {
            onPictureTakingFailed();
            return;
        }
        mAppController.notifyNewMedia(uri);
    }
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
