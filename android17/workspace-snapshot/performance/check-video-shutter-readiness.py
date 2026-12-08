from pathlib import Path
import subprocess
import tempfile

root = Path('/home/debian/osprey-port/lineage')
source = (root / 'packages/apps/Camera2/src/com/android/camera/VideoModule.java').read_text()
body = source.split('    public void onShutterButtonClick() {', 1)[1].split('        boolean stop =', 1)[0]
assert body.count('return;') == 1
java = '''class ReadyCheck {
 boolean mSwitchingCamera, mMediaRecorderRecording, mPreviewing;
 Object mCameraDevice;
 boolean ready() { BODY return true; }
 public static void main(String[] args) {
  int cases = 0;
  for (int bits=0; bits<16; bits++) {
   ReadyCheck c = new ReadyCheck();
   c.mSwitchingCamera = (bits & 1) != 0;
   c.mMediaRecorderRecording = (bits & 2) != 0;
   c.mPreviewing = (bits & 4) != 0;
   c.mCameraDevice = (bits & 8) != 0 ? new Object() : null;
   boolean expected = !c.mSwitchingCamera &&
       (c.mMediaRecorderRecording || (c.mPreviewing && c.mCameraDevice != null));
   if (c.ready() != expected) throw new AssertionError(bits);
   cases++;
  }
  System.out.println(cases + " shutter readiness cases passed; stop remains available");
 }
}'''.replace('BODY', body.replace('return;', 'return false;'))
jdk = root / 'prebuilts/jdk/jdk21/linux-x86/bin'
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'ReadyCheck.java'
    path.write_text(java)
    subprocess.run([str(jdk / 'javac'), str(path)], check=True)
    subprocess.run([str(jdk / 'java'), '-cp', directory, 'ReadyCheck'], check=True)
