from pathlib import Path
import shutil
import subprocess

perf = Path(__file__).resolve().parent
source = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java')
original = source.read_text()
needle = '''        buffer.get(imageBytes);
        buffer.rewind();'''
assert original.count(needle) == 1
diagnostic = '''        long copyWall = SystemClock.uptimeMillis();
        long copyCpu = SystemClock.currentThreadTimeMillis();
        buffer.get(imageBytes);
        long firstCpu = SystemClock.currentThreadTimeMillis() - copyCpu;
        long firstWall = SystemClock.uptimeMillis() - copyWall;
        buffer.rewind();
        copyWall = SystemClock.uptimeMillis();
        copyCpu = SystemClock.currentThreadTimeMillis();
        buffer.get(imageBytes);
        long secondWall = SystemClock.uptimeMillis() - copyWall;
        long secondCpu = SystemClock.currentThreadTimeMillis() - copyCpu;
        ByteBuffer synthetic = ByteBuffer.allocateDirect(imageBytes.length);
        synthetic.put(imageBytes).rewind();
        copyWall = SystemClock.uptimeMillis();
        copyCpu = SystemClock.currentThreadTimeMillis();
        synthetic.get(imageBytes);
        Log.i(TAG, "JPEG copy class=" + buffer.getClass().getName() + " bytes=" + imageBytes.length + " first-wall-ms=" + firstWall
                + " first-cpu-ms=" + firstCpu + " second-wall-ms="
                + secondWall + " second-cpu-ms=" + secondCpu + " synthetic-wall-ms="
                + (SystemClock.uptimeMillis() - copyWall) + " synthetic-cpu-ms="
                + (SystemClock.currentThreadTimeMillis() - copyCpu));
        buffer.rewind();'''
apk = perf / 'Camera2-scoped.apk'
normal = apk.read_bytes()
try:
    source.write_text(original.replace(needle, diagnostic))
    subprocess.run(['python3', str(perf / 'build-camera-scoped.py')], check=True)
    shutil.copy2(apk, perf / 'Camera2-copy-cpu-diagnostic.apk')
finally:
    source.write_text(original)
    apk.write_bytes(normal)
    assert source.read_text() == original and apk.read_bytes() == normal
