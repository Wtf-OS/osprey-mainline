from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');root=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');p=root/'src/libcamera/software_isp/debayer_cpu.cpp';s=p.read_text();(perf/'debayer-before-phase-profile.cpp').write_text(s)
s=s.replace('#include <algorithm>','#include <algorithm>\n#include <chrono>')
a='\tbench_.startFrame();';assert s.count(a)==1;s=s.replace(a,a+'\n\tconst auto phaseStart = std::chrono::steady_clock::now();\n\tstd::array<std::chrono::steady_clock::time_point, 6> phase;\n\tphase.fill(phaseStart);')
markers=[('\tworkPendingMutex_.lock();',0),('    const int noiseMode =',1),('\tif (nv12Output_) {\n\t\tconst size_t ySize',2),('\t\t\tif (ret)\n\t\t\t\tmetadata.status = FrameMetadata::FrameError;\n\t\t\telse if (chromaDenoise_',3),('\t\t\tif (metadata.status != FrameMetadata::FrameError) {\n\t\t\t\tuint8_t *dstY',4),('\tfor (unsigned int i = 0; i < out.planes().size(); ++i)',5)]
for marker,i in markers:
 assert s.count(marker)==1,(i,s.count(marker));s=s.replace(marker,f'\tphase[{i}] = std::chrono::steady_clock::now();\n'+marker)
a='\t\toutputBufferReady.emit(output);';assert s.count(a)==1
log='''		if (metadata.status == FrameMetadata::FrameSuccess && uint64_t(window_.width) * window_.height <= 2000000) {
			auto duration = [&](auto a, auto b) { return std::chrono::duration_cast<std::chrono::microseconds>(b-a).count(); };
			LOG(Debayer, Info) << "Osprey phases seq=" << metadata.sequence
				<< " setup=" << duration(phaseStart,phase[0]) << " raw=" << duration(phase[0],phase[1])
				<< " colour=" << duration(phase[1],phase[2]) << " nv12=" << duration(phase[2],phase[3])
				<< " filter=" << duration(phase[3],phase[4]) << " copy=" << duration(phase[4],phase[5])
				<< " cleanup=" << duration(phase[5],std::chrono::steady_clock::now());
		}
''';s=s.replace(a,log+a);p.write_text(s)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
