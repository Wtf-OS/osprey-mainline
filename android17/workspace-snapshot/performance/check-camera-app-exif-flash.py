from pathlib import Path
import subprocess

base = Path('/home/debian/osprey-port/lineage')
perf = Path(__file__).resolve().parent
s = (base/'packages/apps/Camera2/src/com/android/camera/util/ExifUtil.java').read_text()
a = s.index('        // Requested mode does not prove')
block = s[a:s.index('\n        // White balance',a)]
h = (base/'packages/apps/Camera2/src/com/android/camera/exif/ExifInterface.java').read_text()
a = h.index('interface Flash {')
enum = h[a:h.index('\n    }',a)+6]
code = '''import java.util.HashMap;
class CaptureResult {
 static final int FLASH_STATE=1, FLASH_MODE=2, CONTROL_AE_MODE=3;
 static final int FLASH_STATE_UNAVAILABLE=0, FLASH_STATE_READY=2, FLASH_STATE_FIRED=3, FLASH_STATE_PARTIAL=4;
 static final int FLASH_MODE_OFF=0, FLASH_MODE_SINGLE=1, FLASH_MODE_TORCH=2;
 static final int CONTROL_AE_MODE_ON=1, CONTROL_AE_MODE_ON_AUTO_FLASH=2, CONTROL_AE_MODE_ON_ALWAYS_FLASH=3, CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE=4;
}
class ExifInterface {
 static final int TAG_FLASH=37385;
''' + enum + '''
}
public class CheckCameraAppExifFlash {
 int flash=-1;
 static class Result {
  HashMap<Integer,Integer> values=new HashMap<>();
  Result(Integer state,Integer ae,Integer mode){values.put(1,state);values.put(3,ae);values.put(2,mode);}
  Integer get(int key){return values.get(key);}
 }
 void addExifTag(int tag,Object value){assert tag==37385;flash=((Number)value).intValue();}
 void fill(Result result){
''' + block + '''
 }
 static void test(Integer state,Integer ae,Integer mode,int expected){
  CheckCameraAppExifFlash check=new CheckCameraAppExifFlash();check.fill(new Result(state,ae,mode));
  assert check.flash==expected : state+"/"+ae+"/"+mode+"="+check.flash;
 }
 public static void main(String[] args){
  test(0,1,0,0x20);test(2,1,0,0x10);test(3,3,1,0x09);test(2,3,1,0x08);
  test(3,2,1,0x19);test(2,2,0,0x18);test(3,4,1,0x59);test(4,1,2,0x09);test(0,3,1,0x20);
  test(null,null,null,-1);test(3,null,null,1);test(2,null,null,0);
  test(3,null,0,0x11);test(3,null,1,0x09);
  System.out.println("Camera2 production EXIF flash: 14 mode/state/null cases passed");
 }
}
'''
p = perf/'CheckCameraAppExifFlash.java'
p.write_text(code)
out = Path('/tmp/check-camera-app-exif')
out.mkdir(exist_ok=True)
jdk = base/'prebuilts/jdk/jdk21/linux-x86/bin'
subprocess.run([str(jdk/'javac'),'-d',str(out),str(p)],check=True)
subprocess.run([str(jdk/'java'),'-ea','-cp',str(out),'CheckCameraAppExifFlash'],check=True)
