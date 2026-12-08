from pathlib import Path

root = Path('/home/debian/osprey-port/lineage')
p = root / 'packages/apps/Camera2/src/com/android/camera/Storage.java'
s = p.read_text()
old = '''        if (data.length > 0) {
            Bitmap bitmap = BitmapFactory.decodeByteArray(data, 0, data.length);
            return addImageToMediaStore(resolver, title, date, location, orientation, data.length,
                    bitmap, width, height, mimeType, exif);
        }
        return null;'''
assert s.count(old) == 1
s = s.replace(old, '''        if (data.length == 0) return null;
        ContentValues values = getContentValuesForData(title, date, location, mimeType, true);
        Uri uri = resolver.insert(Media.EXTERNAL_CONTENT_URI, values);
        if (uri == null) throw new IOException("Could not create image in MediaStore");
        try {
            writeJpeg(uri, exif, data, width, height, orientation, resolver);
            return uri;
        } catch (IOException | RuntimeException failure) {
            resolver.delete(uri, null, null);
            throw failure;
        }''')
marker = '    private void writeBitmap(Uri uri, ExifInterface exif, Bitmap bitmap, ContentResolver resolver)'
assert s.count(marker) == 1
s = s.replace(marker, '''    private void writeJpeg(Uri uri, ExifInterface exif, byte[] jpeg, int width,
            int height, int orientation, ContentResolver resolver) throws IOException {
        // Preserve the encoded image instead of decoding and recompressing it.
        try (OutputStream os = resolver.openOutputStream(uri, "w")) {
            if (os == null) throw new IOException("Could not open image output");
            if (exif != null) exif.writeExif(jpeg, os);
            else os.write(jpeg);
        }
        ContentValues values = new ContentValues();
        values.put(Media.WIDTH, width);
        values.put(Media.HEIGHT, height);
        values.put(Media.ORIENTATION, orientation);
        values.put(Media.IS_PENDING, 0);
        resolver.update(uri, values, null, null);
    }

''' + marker)
old = '''        Bitmap bitmap = BitmapFactory.decodeByteArray(jpeg, 0, jpeg.length);
        return updateImage(imageUri, resolver, title, date, location, orientation, jpeg.length,
                bitmap, width, height, mimeType, exif);'''
assert s.count(old) == 1
s = s.replace(old, '''        if (isSessionUri(imageUri)) {
            Uri resultUri = addImage(resolver, title, date, location, orientation,
                    exif, jpeg, width, height, mimeType);
            if (resultUri == null) throw new IOException("Could not save placeholder image");
            sSessionsToContentUris.put(imageUri, resultUri);
            sContentUrisToSessions.put(resultUri, imageUri);
            return resultUri;
        }
        writeJpeg(imageUri, exif, jpeg, width, height, orientation, resolver);
        ContentValues values = getContentValuesForData(title, date, location, mimeType, false);
        resolver.update(imageUri, values, null, null);
        return imageUri;''')
start = s.index('    /** Updates the image values in MediaStore. */')
end = s.index('    private String generateFilepath', start)
s = s[:start] + s[end:]
p.write_text(s)

builder = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/finish-camera-jpeg-metadata.py').read_text()
exec('from pathlib import Path\nimport json, subprocess, zipfile, shutil\n' + builder[builder.index('commands = json.loads'):])
