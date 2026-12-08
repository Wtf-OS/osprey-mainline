from pathlib import Path
import difflib
perf=Path(__file__).resolve().parent;root=Path('/home/debian/osprey-port/lineage/packages/apps/Camera2')
p=root/'src/com/android/camera/CaptureModule.java';s=p.read_text();old=s
needle='        mCameraFacing = getFacingFromCameraId(\n              mSettingsManager.getInteger(mAppController.getModuleScope(), Keys.KEY_CAMERA_ID));'
replacement='        final int initialCameraId = mSettingsManager.getInteger(\n                mAppController.getModuleScope(), Keys.KEY_CAMERA_ID);\n        // The provider may still be publishing cameras after a service restart.\n        if (initialCameraId < 0 || initialCameraId >=\n                mAppController.getCameraProvider().getNumberOfCameras()) {\n            Log.w(TAG, "Selected camera is not available: " + initialCameraId);\n            mShowErrorAndFinish = true;\n            mAppController.getFatalErrorHandler().onGenericCameraAccessFailure();\n            return;\n        }\n        mCameraFacing = getFacingFromCameraId(initialCameraId);'
assert s.count(needle)==1;s=s.replace(needle,replacement)
(perf/'CaptureModule-before-startup-id.java').write_text(old);p.write_text(s)
(perf/'camera-startup-id.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/com/android/camera/CaptureModule.java',tofile='b/src/com/android/camera/CaptureModule.java')))
print('Camera startup validates the selected ID before reading cached characteristics')
