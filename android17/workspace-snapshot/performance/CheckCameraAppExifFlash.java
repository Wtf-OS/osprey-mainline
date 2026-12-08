import java.util.HashMap;
class CaptureResult {
 static final int FLASH_STATE=1, FLASH_MODE=2, CONTROL_AE_MODE=3;
 static final int FLASH_STATE_UNAVAILABLE=0, FLASH_STATE_READY=2, FLASH_STATE_FIRED=3, FLASH_STATE_PARTIAL=4;
 static final int FLASH_MODE_OFF=0, FLASH_MODE_SINGLE=1, FLASH_MODE_TORCH=2;
 static final int CONTROL_AE_MODE_ON=1, CONTROL_AE_MODE_ON_AUTO_FLASH=2, CONTROL_AE_MODE_ON_ALWAYS_FLASH=3, CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE=4;
}
class ExifInterface {
 static final int TAG_FLASH=37385;
interface Flash {
        // LSB
        public static final short DID_NOT_FIRE = 0;
        public static final short FIRED = 1;
        // 1st~2nd bits
        public static final short RETURN_NO_STROBE_RETURN_DETECTION_FUNCTION = 0 << 1;
        public static final short RETURN_STROBE_RETURN_LIGHT_NOT_DETECTED = 2 << 1;
        public static final short RETURN_STROBE_RETURN_LIGHT_DETECTED = 3 << 1;
        // 3rd~4th bits
        public static final short MODE_UNKNOWN = 0 << 3;
        public static final short MODE_COMPULSORY_FLASH_FIRING = 1 << 3;
        public static final short MODE_COMPULSORY_FLASH_SUPPRESSION = 2 << 3;
        public static final short MODE_AUTO_MODE = 3 << 3;
        // 5th bit
        public static final short FUNCTION_PRESENT = 0 << 5;
        public static final short FUNCTION_NO_FUNCTION = 1 << 5;
        // 6th bit
        public static final short RED_EYE_REDUCTION_NO_OR_UNKNOWN = 0 << 6;
        public static final short RED_EYE_REDUCTION_SUPPORT = 1 << 6;
    }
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
        // Requested mode does not prove that the light fired.
        Integer flashState = result.get(CaptureResult.FLASH_STATE);
        if (flashState != null) {
            short flash = ExifInterface.Flash.DID_NOT_FIRE;
            if (flashState == CaptureResult.FLASH_STATE_UNAVAILABLE) {
                flash = ExifInterface.Flash.FUNCTION_NO_FUNCTION;
            } else {
                if (flashState == CaptureResult.FLASH_STATE_FIRED ||
                        flashState == CaptureResult.FLASH_STATE_PARTIAL) {
                    flash |= ExifInterface.Flash.FIRED;
                }
                Integer aeMode = result.get(CaptureResult.CONTROL_AE_MODE);
                Integer flashMode = result.get(CaptureResult.FLASH_MODE);
                if (aeMode != null && (aeMode == CaptureResult.CONTROL_AE_MODE_ON_AUTO_FLASH ||
                        aeMode == CaptureResult.CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE)) {
                    flash |= ExifInterface.Flash.MODE_AUTO_MODE;
                    if (aeMode == CaptureResult.CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE) {
                        flash |= ExifInterface.Flash.RED_EYE_REDUCTION_SUPPORT;
                    }
                } else if ((aeMode != null && aeMode == CaptureResult.CONTROL_AE_MODE_ON_ALWAYS_FLASH) ||
                        (flashMode != null && (flashMode == CaptureResult.FLASH_MODE_SINGLE ||
                                flashMode == CaptureResult.FLASH_MODE_TORCH))) {
                    flash |= ExifInterface.Flash.MODE_COMPULSORY_FLASH_FIRING;
                } else if (flashMode != null && flashMode == CaptureResult.FLASH_MODE_OFF) {
                    flash |= ExifInterface.Flash.MODE_COMPULSORY_FLASH_SUPPRESSION;
                }
            }
            addExifTag(ExifInterface.TAG_FLASH, flash);
        }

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
