from pathlib import Path
import subprocess,tempfile
perf=Path(__file__).resolve().parent;root=Path('/home/debian/osprey-port/lineage')
p=root/'packages/apps/Camera2/src/com/android/camera/CaptureModule.java';s=p.read_text()
a=s.index('        final int initialCameraId =');b=s.index('        mShowErrorAndFinish = !updateCameraCharacteristics();',a);new=s[a:b]
s=(perf/'CaptureModule-before-startup-id.java').read_text();a=s.index('        mCameraFacing = getFacingFromCameraId(');b=s.index('        mShowErrorAndFinish = !updateCameraCharacteristics();',a);old=s[a:b]
prefix='class StartupIdCheck {\n static final String TAG="camera";\n static class Keys {static final int KEY_CAMERA_ID=0;}\n static class Log {static void w(String t,String m){}}\n enum Facing {FRONT,BACK;}\n int id,count,facingCalls,errors;boolean mShowErrorAndFinish;Facing mCameraFacing;\n class Settings {int getInteger(Object scope,int key){return id;}}\n Settings mSettingsManager=new Settings();\n class App {\n  Object getModuleScope(){return null;}\n  App getCameraProvider(){return this;}\n  int getNumberOfCameras(){return count;}\n  App getFatalErrorHandler(){return this;}\n  void onGenericCameraAccessFailure(){errors++;}\n }\n App mAppController=new App();\n Facing getFacingFromCameraId(int id){if(id<0||id>=count)throw new AssertionError("provider access before ID check");facingCalls++;return id==0?Facing.FRONT:Facing.BACK;}\n void init(){\n'
tests='\n }\n public static void main(String[] args){\n  if(args.length>0){StartupIdCheck s=new StartupIdCheck();s.id=1;s.count=0;s.init();return;}\n  for(int[] test:new int[][]{{0,1},{0,0},{2,-1},{2,2},{1,1}}){StartupIdCheck s=new StartupIdCheck();s.count=test[0];s.id=test[1];s.init();assert s.mShowErrorAndFinish&&s.errors==1&&s.facingCalls==0&&s.mCameraFacing==null;}\n  for(int[] test:new int[][]{{1,0},{2,0},{2,1}}){StartupIdCheck s=new StartupIdCheck();s.count=test[0];s.id=test[1];s.init();assert !s.mShowErrorAndFinish&&s.errors==0&&s.facingCalls==1&&s.mCameraFacing!=null;}\n  System.out.println("Actual startup block: empty/partial camera lists, negative/stale IDs and valid rear/front cases passed");\n }\n}\n'
java=root/'prebuilts/jdk/jdk21/linux-x86/bin'
with tempfile.TemporaryDirectory() as d:
 folder=Path(d)
 for label,block in [('new',new),('old',old)]:
  source=folder/'StartupIdCheck.java';source.write_text(prefix+block+tests)
  subprocess.run([str(java/'javac'),str(source)],check=True)
  r=subprocess.run([str(java/'java'),'-ea','-cp',str(folder),'StartupIdCheck',*(['regression'] if label=='old' else [])],capture_output=True,text=True)
  if label=='new':assert r.returncode==0,r.stderr;print(r.stdout.strip())
  else:assert r.returncode!=0 and 'provider access before ID check' in r.stderr;print('Old startup block reproduces the empty-list failure')
with tempfile.TemporaryDirectory() as d:
 dest=Path(d)/'src/com/android/camera/CaptureModule.java';dest.parent.mkdir(parents=True);dest.write_bytes((perf/'CaptureModule-before-startup-id.java').read_bytes())
 subprocess.run(['patch','-p1','-i',str(perf/'camera-startup-id.patch')],cwd=d,check=True)
 assert dest.read_bytes()==p.read_bytes()
print('Startup patch reconstructs current CaptureModule exactly')
