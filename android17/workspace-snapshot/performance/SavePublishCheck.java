
import java.io.*;
import java.util.*;
class SavePublishCheck {
 static class Uri {}
 static class Location {}
 static class Media {static final Uri EXTERNAL_CONTENT_URI=new Uri();static final String WIDTH="width",HEIGHT="height",ORIENTATION="orientation",IS_PENDING="is_pending";}
 static class ContentValues extends HashMap<String,Object>{}
 static class ResolverStream extends ByteArrayOutputStream {boolean closed,failWrite,failClose;List<String> events;ResolverStream(List<String> e){events=e;}public void write(byte[] b)throws IOException{events.add("write");if(failWrite)throw new IOException("write");super.write(b);}public void close()throws IOException{events.add("close");closed=true;if(failClose)throw new IOException("close");super.close();}}
 static class ContentResolver {
  List<String> events=new ArrayList<>();ResolverStream stream=new ResolverStream(events);int rows=1,deletes;boolean nullInsert,nullOutput,failPublish;ContentValues published;
  Uri insert(Uri uri,ContentValues values){events.add("insert");assert values.get(Media.IS_PENDING).equals(1);return nullInsert?null:new Uri();}
  OutputStream openOutputStream(Uri uri,String mode){events.add("open");assert mode.equals("w");return nullOutput?null:stream;}
  int update(Uri uri,ContentValues values,Object where,Object args){events.add("publish");assert stream.closed;published=values;if(failPublish)throw new IllegalStateException("provider");return rows;}
  int delete(Uri uri,Object where,Object args){events.add("delete");++deletes;return 1;}
 }
 static class ExifInterface {boolean fail;void writeExif(byte[] bytes,OutputStream out)throws IOException{if(fail)throw new IOException("exif");out.write(bytes);}}
 ContentValues getContentValuesForData(String title,long date,Location location,String mime,boolean pending){ContentValues v=new ContentValues();v.put(Media.IS_PENDING,pending?1:0);return v;}
    public Uri addImage(ContentResolver resolver, String title, long date,
            Location location, int orientation, ExifInterface exif, byte[] data, int width,
            int height, String mimeType) throws IOException {

        if (data.length == 0) return null;
        ContentValues values = getContentValuesForData(title, date, location, mimeType, true);
        Uri uri = resolver.insert(Media.EXTERNAL_CONTENT_URI, values);
        if (uri == null) throw new IOException("Could not create image in MediaStore");
        try {
            writeJpeg(uri, exif, data, width, height, orientation, resolver);
            return uri;
        } catch (IOException | RuntimeException failure) {
            resolver.delete(uri, null, null);
            throw failure;
        }
    }
    private void writeJpeg(Uri uri, ExifInterface exif, byte[] jpeg, int width,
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
        if (resolver.update(uri, values, null, null) != 1) {
            throw new IOException("Could not publish saved image");
        }
    }
 Uri save(ContentResolver resolver,ExifInterface exif)throws IOException{return addImage(resolver,"photo",1,null,90,exif,new byte[]{1,2,3},4152,3120,"image/jpeg");}
 public static void main(String[] args)throws Exception{
  SavePublishCheck storage=new SavePublishCheck();
  for(ExifInterface exif:new ExifInterface[]{null,new ExifInterface()}){
   ContentResolver r=new ContentResolver();assert storage.save(r,exif)!=null;
   assert r.events.equals(List.of("insert","open","write","close","publish"));assert r.deletes==0;
   assert r.published.get(Media.IS_PENDING).equals(0)&&r.published.get(Media.WIDTH).equals(4152)&&r.published.get(Media.HEIGHT).equals(3120)&&r.published.get(Media.ORIENTATION).equals(90);
   assert Arrays.equals(r.stream.toByteArray(),new byte[]{1,2,3});
  }
  for(int rows:new int[]{0,2}){ContentResolver r=new ContentResolver();r.rows=rows;try{storage.save(r,null);throw new AssertionError();}catch(IOException expected){}assert r.deletes==1&&r.events.get(r.events.size()-1).equals("delete");}
  {ContentResolver r=new ContentResolver();r.nullInsert=true;try{storage.save(r,null);throw new AssertionError();}catch(IOException expected){}assert r.deletes==0&&r.events.equals(List.of("insert"));}
  {ContentResolver r=new ContentResolver();r.nullOutput=true;try{storage.save(r,null);throw new AssertionError();}catch(IOException expected){}assert r.deletes==1&&!r.events.contains("publish");}
  {ContentResolver r=new ContentResolver();r.stream.failWrite=true;try{storage.save(r,null);throw new AssertionError();}catch(IOException expected){}assert r.stream.closed&&r.deletes==1&&!r.events.contains("publish");}
  {ContentResolver r=new ContentResolver();r.stream.failClose=true;try{storage.save(r,null);throw new AssertionError();}catch(IOException expected){}assert r.deletes==1&&!r.events.contains("publish");}
  {ContentResolver r=new ContentResolver();ExifInterface exif=new ExifInterface();exif.fail=true;try{storage.save(r,exif);throw new AssertionError();}catch(IOException expected){}assert r.stream.closed&&r.deletes==1&&!r.events.contains("publish");}
  {ContentResolver r=new ContentResolver();r.failPublish=true;try{storage.save(r,null);throw new AssertionError();}catch(IllegalStateException expected){}assert r.stream.closed&&r.deletes==1;}
  {ContentResolver r=new ContentResolver();assert storage.addImage(r,"photo",1,null,0,null,new byte[0],1,1,"image/jpeg")==null;assert r.events.isEmpty();}
  System.out.println("Production save: close before publish, metadata, confirmed row, empty/null/write/EXIF/close/provider failures and pending-row cleanup passed");
 }
}
