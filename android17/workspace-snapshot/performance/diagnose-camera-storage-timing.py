"""Temporarily instrument existing storage operations without changing ordering."""
from pathlib import Path
import hashlib
import shutil

perf = Path(__file__).resolve().parent
source = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/Storage.java')
backup = perf / 'Storage-before-io-timing.java'
assert not backup.exists(), 'Preserve original storage checkpoint'
before = source.read_text()
after = before
old = '''        Uri uri = resolver.insert(Media.EXTERNAL_CONTENT_URI, values);
        if (uri == null) throw new IOException("Could not create image in MediaStore");'''
new = '''        long insertStart = android.os.SystemClock.uptimeMillis();
        Uri uri = resolver.insert(Media.EXTERNAL_CONTENT_URI, values);
        Log.i(TAG, "JPEG_IO insert-ms=" + (android.os.SystemClock.uptimeMillis() - insertStart));
        if (uri == null) throw new IOException("Could not create image in MediaStore");'''
assert after.count(old) == 1
after = after.replace(old, new)
old = '''        // Preserve the encoded image instead of decoding and recompressing it.
        try (OutputStream os = resolver.openOutputStream(uri, "w")) {'''
new = '''        // Preserve the encoded image instead of decoding and recompressing it.
        long ioStart = android.os.SystemClock.uptimeMillis(), opened, encoded;
        try (OutputStream os = resolver.openOutputStream(uri, "w")) {
            opened = android.os.SystemClock.uptimeMillis();'''
assert after.count(old) == 1
after = after.replace(old, new)
old = '''            else os.write(jpeg);
        }
        ContentValues values = new ContentValues();'''
new = '''            else os.write(jpeg);
            encoded = android.os.SystemClock.uptimeMillis();
        }
        long closed = android.os.SystemClock.uptimeMillis();
        ContentValues values = new ContentValues();'''
assert after.count(old) == 1
after = after.replace(old, new)
old = '''            throw new IOException("Could not publish saved image");
        }
    }'''
new = '''            throw new IOException("Could not publish saved image");
        }
        Log.i(TAG, "JPEG_IO bytes=" + jpeg.length + " open-ms=" + (opened - ioStart)
                + " write-ms=" + (encoded - opened) + " close-ms=" + (closed - encoded)
                + " publish-ms=" + (android.os.SystemClock.uptimeMillis() - closed));
    }'''
assert after.count(old) == 1
after = after.replace(old, new)
apk = perf / 'Camera2-scoped.apk'
assert hashlib.sha256(apk.read_bytes()).hexdigest() == '629e874757a2ca0ca8b1d1b230f20f42dd1e0eaa456411e314194722c55580a2'
shutil.copy2(apk, perf / 'Camera2-before-io-timing.apk')
backup.write_text(before)
source.write_text(after)
print('Storage timing only; restore Storage-before-io-timing.java after measurement')
