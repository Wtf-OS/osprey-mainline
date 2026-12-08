from pathlib import Path
import difflib
import hashlib
import shutil

perf = Path(__file__).resolve().parent
source = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/app/CameraController.java')
backup = perf / 'CameraController-before-empty-refresh.java'
assert not backup.exists(), 'Preserve original checkpoint'
before = source.read_text()
old = '''    public int getNumberOfCameras() {
        if (mInfo == null) {
            return 0;
        }
        return mInfo.getNumberOfCameras();
    }'''
new = '''    public int getNumberOfCameras() {
        // An empty enumeration during service startup must not remain cached.
        if (mInfo == null || mInfo.getNumberOfCameras() == 0) {
            CameraAgent agent = mUsingNewApi ? mCameraAgentNg : mCameraAgent;
            mInfo = agent.getCameraDeviceInfo();
        }
        return mInfo == null ? 0 : mInfo.getNumberOfCameras();
    }'''
assert before.count(old) == 1
after = before.replace(old, new)
assert after.count('if (mInfo == null) {') == 6
after = after.replace('if (mInfo == null) {', 'if (getNumberOfCameras() == 0) {')
apk = perf / 'Camera2-scoped.apk'
assert hashlib.sha256(apk.read_bytes()).hexdigest() == '629e874757a2ca0ca8b1d1b230f20f42dd1e0eaa456411e314194722c55580a2'
shutil.copy2(apk, perf / 'Camera2-before-empty-refresh.apk')
backup.write_text(before)
source.write_text(after)
(perf / 'camera-empty-enumeration-refresh.patch').write_text(''.join(difflib.unified_diff(
    before.splitlines(True), after.splitlines(True), fromfile='a/src/com/android/camera/app/CameraController.java',
    tofile='b/src/com/android/camera/app/CameraController.java')))
