from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');root=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p=root/'src/libcamera/software_isp/debayer_cpu.cpp';s=p.read_text();(perf/'debayer-before-video-profile.cpp').write_text(s);s=s.replace('#include <algorithm>','#include <algorithm>\n#include <chrono>');a='\tbench_.startFrame();';assert s.count(a)==1;s=s.replace(a,a+'\n\tconst auto profileStart = std::chrono::steady_clock::now();');a='\t\toutputBufferReady.emit(output);';assert s.count(a)==1;s=s.replace(a,'\t\tif (uint64_t(window_.width) * window_.height <= 2000000)\n\t\t\tLOG(Debayer, Info) << "Osprey video ISP sequence=" << metadata.sequence\n\t\t\t\t<< " us=" << std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - profileStart).count();\n'+a);p.write_text(s)
p=root/'src/android/yuv/post_processor_yuv.cpp';s=p.read_text();(perf/'yuv-before-video-profile.cpp').write_text(s);a='''	if (processUs > 10000)
		LOG(YUV, Info) << "YUV output processing took us=" << processUs;''';assert s.count(a)==1;s=s.replace(a,'\tLOG(YUV, Info) << "Osprey video YUV sequence=" << source.metadata().sequence\n\t\t<< " stream=" << streamBuffer->stream << " us=" << processUs;');p.write_text(s)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
