from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port'); root=base/'libcamera-osprey'; perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p=root/'src/libcamera/software_isp/debayer_cpu.cpp'; s=p.read_text(); (perf/'debayer-before-latency-probe.cpp').write_text(s)
s=s.replace('#include <algorithm>','#include <algorithm>\n#include <chrono>')
a='\tbench_.startFrame();'; assert s.count(a)==1
s=s.replace(a,a+'\n\tconst auto probeStart = std::chrono::steady_clock::now();\n\tauto probeRawDone = probeStart;')
a='\t\tdmaSyncers.clear();'; assert s.count(a)==1
s=s.replace(a,'\t\tif (window_.width * window_.height > 8000000)\n\t\t\tLOG(Debayer, Info) << "Osprey latency ISP " << window_\n\t\t\t\t<< " raw_us=" << std::chrono::duration_cast<std::chrono::microseconds>(probeRawDone - probeStart).count()\n\t\t\t\t<< " total_us=" << std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - probeStart).count();\n'+a)
a='    const int noiseMode ='; assert s.count(a)==1
s=s.replace(a,'\tprobeRawDone = std::chrono::steady_clock::now();\n'+a);p.write_text(s)
p=root/'src/android/jpeg/post_processor_jpeg.cpp';s=p.read_text();(perf/'postprocessor-before-latency-probe.cpp').write_text(s)
a='\tASSERT(encoder_);';assert s.count(a)==1;s=s.replace(a,a+'\n\tconst auto probeStart = std::chrono::steady_clock::now();')
a='\tint jpeg_size = encoder_->encode(streamBuffer, exif.data(), quality);';assert s.count(a)==1
s=s.replace(a,'\tconst auto probeEncodeStart = std::chrono::steady_clock::now();\n'+a+'\n\tLOG(JPEG, Info) << "Osprey latency JPEG " << streamSize_\n\t\t<< " metadata_thumbnail_us=" << std::chrono::duration_cast<std::chrono::microseconds>(probeEncodeStart - probeStart).count()\n\t\t<< " encode_us=" << std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - probeEncodeStart).count();');p.write_text(s)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
