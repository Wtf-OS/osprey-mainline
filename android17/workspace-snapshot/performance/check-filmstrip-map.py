from pathlib import Path
import tempfile, subprocess

src = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/data/FilmstripItemList.java')
jdk = Path('/home/debian/osprey-port/lineage/prebuilts/jdk/jdk21/linux-x86/bin')
with tempfile.TemporaryDirectory(prefix='camera-filmstrip-') as directory:
    root = Path(directory)
    files = {
        'android/net/Uri.java': '''package android.net;
public class Uri {
 private final String value;
 public Uri(String value) { this.value = value; }
 public boolean equals(Object other) { return other instanceof Uri && value.equals(((Uri)other).value); }
 public int hashCode() { return value.hashCode(); }
}''',
        'com/android/camera/debug/Log.java': '''package com.android.camera.debug;
public class Log {
 public static class Tag { public Tag(String s) {} }
 public static void w(Tag t, String s, Throwable e) {}
}''',
        'com/android/camera/data/FilmstripItem.java': '''package com.android.camera.data;
import android.net.Uri;
public class FilmstripItem {
 private final Uri uri;
 public FilmstripItem(Uri uri) { this.uri = uri; }
 public FilmstripItem getData() { return this; }
 public Uri getUri() { return uri; }
}''',
        'Check.java': '''import android.net.Uri;
import com.android.camera.data.*;
public class Check {
 public static void main(String[] args) {
  Uri session = new Uri("session"), photo = new Uri("photo");
  FilmstripItemList list = new FilmstripItemList();
  FilmstripItem old = new FilmstripItem(photo), saved = new FilmstripItem(photo);
  list.add(old); list.add(new FilmstripItem(session));
  list.set(1, saved);
  assert list.get(session) == null;
  assert list.get(photo) == saved;
  list.remove(0);
  assert list.size() == 1 && list.get(photo) == saved && list.indexOf(photo) == 0;
  list.remove(0);
  assert list.get(photo) == null && list.indexOf(photo) == -1;
  assert list.remove(9) == null && list.size() == 0;
  System.out.println("Filmstrip URI replacement and duplicate removal: PASS");
 }
}''',
        'com/android/camera/data/FilmstripItemList.java': src.read_text(),
    }
    for name, content in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    subprocess.run([str(jdk / 'javac'), '-d', str(root)] +
                   [str(root / name) for name in files], check=True)
    subprocess.run([str(jdk / 'java'), '-ea', '-cp', str(root), 'Check'], check=True)
