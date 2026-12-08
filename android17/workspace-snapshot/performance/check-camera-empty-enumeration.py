from pathlib import Path
import subprocess
import tempfile

root = Path('/home/debian/osprey-port/lineage')
source = (root / 'packages/apps/Camera2/src/com/android/camera/app/CameraController.java').read_text()
methods = []
for signature in ('public int getNumberOfCameras()', 'public int getFirstBackCameraId()',
                  'public int getFirstFrontCameraId()', 'public boolean isFrontFacingCamera(int id)',
                  'public boolean isBackFacingCamera(int id)',
                  'public CameraDeviceInfo.Characteristics getCharacteristics(int cameraId)'):
    start = source.index(signature)
    methods.append(source[start:source.index('\n    }', start)+6])
java = '''class EmptyCameraCheck {
 static class Log { static void e(Object a,String b) {} }
 Object TAG;
 static class CameraDeviceInfo {
  int count; CameraDeviceInfo(int n) {count=n;}
  int getNumberOfCameras(){return count;}
  int getFirstBackCameraId(){return count>0 ? 0 : -1;}
  int getFirstFrontCameraId(){return count>1 ? 1 : -1;}
  class Characteristics {
   int id; Characteristics(int i){id=i;}
   boolean isFacingFront(){return id==1;} boolean isFacingBack(){return id==0;}
  }
  Characteristics getCharacteristics(int i){return i>=0&&i<count ? new Characteristics(i) : null;}
 }
 static class CameraAgent {
  int calls; CameraDeviceInfo next;
  CameraDeviceInfo getCameraDeviceInfo(){calls++;return next;}
 }
 CameraDeviceInfo mInfo;
 CameraAgent mCameraAgent=new CameraAgent(),mCameraAgentNg=new CameraAgent();
 boolean mUsingNewApi;
 METHODS
 public static void main(String[] args) {
  int cases=0;
  for (boolean ng:new boolean[]{false,true}) for(int accessor=0;accessor<6;accessor++) {
   EmptyCameraCheck c=new EmptyCameraCheck(); c.mUsingNewApi=ng;
   c.mInfo=new CameraDeviceInfo(0);
   CameraAgent a=ng?c.mCameraAgentNg:c.mCameraAgent;
   a.next=new CameraDeviceInfo(2);
   switch(accessor) {
    case 0: assert c.getNumberOfCameras()==2; break;
    case 1: assert c.getFirstBackCameraId()==0; break;
    case 2: assert c.getFirstFrontCameraId()==1; break;
    case 3: assert c.isFrontFacingCamera(1); break;
    case 4: assert c.isBackFacingCamera(0); break;
    case 5: assert c.getCharacteristics(1)!=null; break;
   }
   assert a.calls==1;
   a.next=null; assert c.getNumberOfCameras()==2 && a.calls==1;
   cases++;
  }
  EmptyCameraCheck c=new EmptyCameraCheck();
  assert c.getNumberOfCameras()==0 && c.mCameraAgent.calls==1;
  c.mCameraAgent.next=new CameraDeviceInfo(0);
  assert c.getFirstBackCameraId()==-1 && c.getCharacteristics(0)==null;
  c.mCameraAgent.next=new CameraDeviceInfo(2);
  assert c.getNumberOfCameras()==2;
  System.out.println((cases+1)+" production enumeration cases passed; null/empty recovery and valid cache retained");
 }
}'''.replace('METHODS', '\n'.join(methods))
jdk = root / 'prebuilts/jdk/jdk21/linux-x86/bin'
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'EmptyCameraCheck.java'
    path.write_text(java)
    subprocess.run([str(jdk/'javac'),str(path)],check=True)
    subprocess.run([str(jdk/'java'),'-ea','-cp',directory,'EmptyCameraCheck'],check=True)
