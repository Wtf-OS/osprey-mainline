"""Execute the production close body against an ordered callback queue."""
from pathlib import Path
import subprocess
import tempfile

root = Path('/home/debian/osprey-port/lineage')
source = (root / 'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java').read_text()
body = source.split('    public void close() {', 1)[1].split('\n    public Size[]', 1)[0]
assert body.rstrip().endswith('}')
body = body.rstrip()[:-1]
save = source.split('    private void saveJpegPicture(', 1)[1].split('\n    /**', 1)[0]
assert 'mCaptureImageReader' not in save, 'Background save cannot use closed reader'
java = '''import java.util.*;
class CloseCheck {
 static class CameraAccessException extends Exception {}
 static class Log { static void w(Object a,String b) {} static void e(Object a,String b) {} }
 Object TAG;
 boolean mIsClosed, copied, readerClosed, threadQuit, throwAbort;
 final List<String> events = new ArrayList<>();
 final LinkedList<Object> mCaptureQueue = new LinkedList<>();
 final LinkedList<Runnable> pending = new LinkedList<>();
 class Session { void abortCaptures() throws CameraAccessException {
  events.add("abort"); if (throwAbort) throw new CameraAccessException(); } }
 Session mCaptureSession;
 class Device { void close() { events.add("device"); } }
 final Device mDevice = new Device();
 class Reader { void close() { if (!copied || readerClosed) throw new AssertionError();
  readerClosed=true; events.add("reader"); } }
 final Reader mCaptureImageReader = new Reader();
 class Handler { boolean post(Runnable r) { pending.add(r); return true; } }
 final Handler mCameraHandler = new Handler();
 class ThreadStub { void quitSafely() {
  if (!readerClosed || !mCaptureQueue.isEmpty()) throw new AssertionError();
  threadQuit=true; events.add("quit"); } }
 final ThreadStub mCameraThread = new ThreadStub();
 void cancelAfCaptureWait() { events.add("cancelAF"); }
 public void close() { BODY }
 public static void main(String[] args) {
  int count=0;
  for (boolean session : new boolean[]{false,true}) {
   for (boolean failure : new boolean[]{false,true}) {
    CloseCheck c=new CloseCheck(); c.throwAbort=failure;
    if (session) c.mCaptureSession=c.new Session();
    c.mCaptureQueue.add(new Object());
    c.pending.add(() -> { if (c.readerClosed) throw new AssertionError();
     c.copied=true; c.events.add("copy"); });
    c.close(); c.close();
    if (!c.mIsClosed || c.readerClosed || c.threadQuit || c.pending.size()!=2)
     throw new AssertionError(c.events);
    while (!c.pending.isEmpty()) c.pending.remove().run();
    if (!c.readerClosed || !c.threadQuit || !c.mCaptureQueue.isEmpty() ||
        c.events.indexOf("copy") > c.events.indexOf("reader") ||
        c.events.indexOf("device") > c.events.indexOf("reader")) throw new AssertionError(c.events);
    c.close(); if (!c.pending.isEmpty()) throw new AssertionError();
    count++;
   }
  }
  System.out.println(count+" production close cases passed: copy before release, abort failure, idempotence");
 }
}'''.replace('BODY', body)
jdk = root / 'prebuilts/jdk/jdk21/linux-x86/bin'
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'CloseCheck.java'
    path.write_text(java)
    subprocess.run([str(jdk / 'javac'), str(path)], check=True)
    subprocess.run([str(jdk / 'java'), '-cp', directory, 'CloseCheck'], check=True)
