from pathlib import Path
import subprocess,tempfile
source=Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/widget/FilmstripView.java').read_text()
def method(name):
 start=source.index('        public void '+name+'() {');at=source.index('{',start);depth=1;end=at+1
 while depth:
  depth+=(source[end]=='{')-(source[end]=='}');end+=1
 return source[start:end]
code="""class FilmstripHiddenCheck {
 static class Log {static void i(String tag,String text){}}
 static class Filmstrip {boolean shown;boolean isShown(){return shown;}}
 static class Data {int recycled,tiny,thumb,full;void recycle(Object v){recycled++;}void renderTiny(Object v){tiny++;}void renderThumbnail(Object v){thumb++;}void renderFullRes(Object v){full++;}}
 static class Item {
  enum RenderSize {NONE,TINY,THUMBNAIL,FULL_RES}
  static final String TAG="test";int mIndex;
  Filmstrip mFilmstrip=new Filmstrip();Data mData=new Data();Object mView=new Object();RenderSize mRenderSize=RenderSize.TINY;
"""
code+='\n'.join(method(x) for x in ['suspendRendering','renderTiny','renderThumbnail','renderFullRes'])
code+="""
 }
 public static void main(String[] args){
  Item i=new Item();i.renderThumbnail();assert i.mData.recycled==1 && i.mData.thumb==0 && i.mRenderSize==Item.RenderSize.NONE;
  i.renderFullRes();i.renderTiny();assert i.mData.recycled==1 && i.mData.full==0 && i.mData.tiny==0;
  i.mFilmstrip.shown=true;i.renderThumbnail();i.renderThumbnail();assert i.mData.thumb==1 && i.mRenderSize==Item.RenderSize.THUMBNAIL;
  i.renderFullRes();assert i.mData.full==1;i.mFilmstrip.shown=false;i.renderTiny();assert i.mData.recycled==2;
  i.mFilmstrip.shown=true;i.renderTiny();assert i.mData.tiny==1;i.suspendRendering();i.renderFullRes();assert i.mData.full==2;
  System.out.println("Actual Filmstrip rendering methods: hidden cancellation, idempotence and visible resume passed");
 }
}
"""
jdk=Path('/home/debian/osprey-port/lineage/prebuilts/jdk/jdk21/linux-x86/bin')
with tempfile.TemporaryDirectory() as directory:
 p=Path(directory);(p/'FilmstripHiddenCheck.java').write_text(code)
 subprocess.run([str(jdk/'javac'),str(p/'FilmstripHiddenCheck.java')],check=True)
 subprocess.run([str(jdk/'java'),'-ea','-cp',str(p),'FilmstripHiddenCheck'],check=True)
assert 'if (!isShown()) item.suspendRendering();' in source
assert 'if (inFullScreen() || inZoomView()) renderFullRes(BUFFER_CENTER);' in source
