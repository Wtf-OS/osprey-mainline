from pathlib import Path
import difflib
perf=Path(__file__).resolve().parent
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
s=p.read_text();old=s
assert 'stillPhase' not in s
(perf/'debayer-before-still-phase-profile.cpp').write_text(s)
if '#include <chrono>' not in s:s=s.replace('#include <algorithm>','#include <algorithm>\n#include <chrono>')
a='\tbench_.startFrame();';assert s.count(a)==1
s=s.replace(a,a+'\n\tconst auto stillPhaseStart = std::chrono::steady_clock::now();\n\tstd::array<std::chrono::steady_clock::time_point, 7> stillPhase;\n\tstillPhase.fill(stillPhaseStart);')
markers=[('\tworkPendingMutex_.lock();',0),('    const int noiseMode =',1),('\tif (nv12Output_) {\n\t\tconst size_t ySize',2),('\t\t\tif (ret)\n\t\t\t\tmetadata.status = FrameMetadata::FrameError;\n\t\t\telse if (chromaDenoise_',3),('\t\t\tif (metadata.status != FrameMetadata::FrameError && lumaDenoise_',4),('\t\t\tif (metadata.status != FrameMetadata::FrameError) {\n\t\t\t\tuint8_t *dstY',5),('\tfor (unsigned int i = 0; i < out.planes().size(); ++i)',6)]
for marker,i in markers:
 assert s.count(marker)==1,(i,s.count(marker))
 s=s.replace(marker,'\tstillPhase['+str(i)+'] = std::chrono::steady_clock::now();\n'+marker)
a='\t\toutputBufferReady.emit(output);';assert s.count(a)==1
log='\t\tif (metadata.status == FrameMetadata::FrameSuccess && uint64_t(window_.width) * window_.height > 8000000) {\n\t\t\tauto duration = [&](auto a, auto b) { return std::chrono::duration_cast<std::chrono::microseconds>(b-a).count(); };\n\t\t\tLOG(Debayer, Info) << "Osprey still phases seq=" << metadata.sequence\n\t\t\t\t<< " setup=" << duration(stillPhaseStart,stillPhase[0]) << " raw=" << duration(stillPhase[0],stillPhase[1])\n\t\t\t\t<< " control=" << duration(stillPhase[1],stillPhase[2]) << " colour-nv12=" << duration(stillPhase[2],stillPhase[3])\n\t\t\t\t<< " chroma=" << duration(stillPhase[3],stillPhase[4]) << " luma=" << duration(stillPhase[4],stillPhase[5])\n\t\t\t\t<< " copy=" << duration(stillPhase[5],stillPhase[6]) << " cleanup=" << duration(stillPhase[6],std::chrono::steady_clock::now());\n\t\t}\n'
s=s.replace(a,log+a)
p.write_text(s)
(perf/'camera-still-phases-diagnostic.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/software_isp/debayer_cpu.cpp',tofile='b/src/libcamera/software_isp/debayer_cpu.cpp')))
print('Temporary still phase timing added; filtering and output unchanged')
