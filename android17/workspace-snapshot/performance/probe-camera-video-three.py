from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');p=base/'libcamera-osprey/src/android/camera_device.cpp';s=p.read_text();(perf/'camera-device-before-video-three.cpp').write_text(s)
a='''		if (streamConfig.config.pixelFormat == formats::NV12 && yuvStreams > 1)
			streamConfig.streams[0].type = CameraStream::Type::Internal;''';b='''		if (streamConfig.config.pixelFormat == formats::NV12 && yuvStreams > 1) {
			streamConfig.streams[0].type = CameraStream::Type::Internal;
			if (uint64_t(streamConfig.config.size.width) * streamConfig.config.size.height <= 2000000)
				streamConfig.config.bufferCount = 3;
		}''';assert s.count(a)==1;s=s.replace(a,b);p.write_text(s)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
