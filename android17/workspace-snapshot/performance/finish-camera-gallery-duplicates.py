from pathlib import Path
root = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2')
p = root / 'src/com/android/camera/data/CameraFilmstripDataAdapter.java'
s = p.read_text()
old = '''    public void updateItemAt(final int pos, FilmstripItem item) {
        final Uri uri = item.getData().getUri();
        int oldPos = findByContentUri(uri);
        mFilmstripItems.set(pos, item);
        updateMetadataAt(pos, true /* forceItemUpdate */);

        if ((oldPos != -1) && (oldPos != pos)) {
            Log.v(TAG, "found duplicate data: " + uri);
            removeAt(oldPos);
        }
    }'''
assert s.count(old) == 1
s = s.replace(old, '''    public void updateItemAt(int pos, FilmstripItem item) {
        final Uri uri = item.getData().getUri();
        int oldPos = findByContentUri(uri);
        mFilmstripItems.set(pos, item);
        if ((oldPos != -1) && (oldPos != pos)) {
            // Removing a duplicate view must not delete its shared photo file.
            FilmstripItem duplicate = mFilmstripItems.remove(oldPos);
            if (mListener != null) mListener.onFilmstripItemRemoved(oldPos, duplicate);
            if (oldPos < pos) pos--;
        }
        updateMetadataAt(pos, true /* forceItemUpdate */);
    }''')
p.write_text(s)
p = root / 'src/com/android/camera/data/FilmstripItemList.java'
s = p.read_text().replace('''            mUriMap.remove(removedItem);''', '''            Uri uri = removedItem.getData().getUri();
            if (mUriMap.get(uri) == removedItem) mUriMap.remove(uri);''')
s = s.replace('''        mList.set(pos, data);
        mUriMap.put(data.getData().getUri(), data);''', '''        FilmstripItem previous = mList.set(pos, data);
        Uri previousUri = previous.getData().getUri();
        if (mUriMap.get(previousUri) == previous) mUriMap.remove(previousUri);
        mUriMap.put(data.getData().getUri(), data);''')
p.write_text(s)
p = root / 'src/com/android/camera/session/CaptureSessionImpl.java'
s = p.read_text()
assert s.count('futureResult.set(Optional.fromNullable(mUri));') == 1
s = s.replace('futureResult.set(Optional.fromNullable(mUri));',
              'futureResult.set(Optional.fromNullable(mContentUri));')
p.write_text(s)
builder = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/finish-camera-jpeg-metadata.py').read_text()
exec('from pathlib import Path\nimport json, subprocess, zipfile, shutil\nroot = Path("/home/debian/osprey-port/lineage")\n' + builder[builder.index('commands = json.loads'):])
