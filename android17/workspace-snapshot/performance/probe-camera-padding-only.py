from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');p=base/'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp'
old='''			std::fill(y, y + ySize, 16);
			std::fill(uv, uv + uvSize, 128);'''
new='''			// ARGBToNV12 overwrites active pixels; initialize only row padding.
			if (nv12Stride_ > window_.width)
				for (unsigned int row = 0; row < window_.height; ++row)
					std::fill(y + row * nv12Stride_ + window_.width,
						  y + (row + 1) * nv12Stride_, 16);
			const unsigned int uvWidth = ((window_.width + 1) / 2) * 2;
			if (nv12Stride_ > uvWidth)
				for (unsigned int row = 0; row < (window_.height + 1) / 2; ++row)
					std::fill(uv + row * nv12Stride_ + uvWidth,
						  uv + (row + 1) * nv12Stride_, 128);'''
s=p.read_text();assert s.count(old)==1;p.write_text(s.replace(old,new))
s=(perf/'debayer-before-video-profile.cpp').read_text();assert s.count(old)==1;(perf/'debayer-padding-production.cpp').write_text(s.replace(old,new))
subprocess.run(['python3',str(perf/'check-camera-inplace-luma.py')],check=True)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
