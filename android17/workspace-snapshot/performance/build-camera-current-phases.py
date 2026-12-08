from pathlib import Path
import os,subprocess,json,hashlib,difflib,shutil
base=Path('/home/debian/osprey-port');root=base/'libcamera-osprey'
perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
files=['src/libcamera/pipeline/simple/simple.cpp','src/libcamera/software_isp/debayer_cpu.cpp','src/android/jpeg/post_processor_jpeg.cpp','src/android/camera_device.cpp']
original={f:(root/f).read_bytes() for f in files};patch=[]
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b)
try:
 for f in files:
  s=original[f].decode()
  if '#include <chrono>' not in s:s=s.replace('#include <algorithm>','#include <algorithm>\n#include <chrono>') if '#include <algorithm>' in s else s.replace('#include <', '#include <chrono>\n#include <',1)
  if f.endswith('/simple.cpp'):
   a='int SimplePipelineHandler::start(Camera *camera, [[maybe_unused]] const ControlList *controls)\n{'
   s=replace(s,a,a+'\n const auto phaseStart=std::chrono::steady_clock::now();\n auto phase=[&](const char *name){LOG(SimplePipeline, Info) << "OspreyPhase start " << name << " us=" << std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-phaseStart).count();};')
   for a,label in [('\tvideo->bufferReady.connect(data, &SimpleCameraData::imageBufferReady);','allocated'),('\tret = video->streamOn();','before-stream'),('\n\n\tif (data->useConversion_) {\n\t\tif (data->converter_)','streamed'),('\tconst bool restoreFocus = data->focusState_ == controls::AfStateFocused;','isp-and-queued')]:
    if label=="streamed":
     at=s.index(a,s.index("int SimplePipelineHandler::start("));s=s[:at]+' phase("streamed");\n'+s[at:]
    else:s=replace(s,a,' phase("'+label+'");\n'+a)
   a='\treturn 0;\n}\n\nvoid SimplePipelineHandler::stopDevice'
   s=replace(s,a,' phase("ready");\n'+a)
  elif f.endswith('/debayer_cpu.cpp'):
   s=replace(s,'\tbench_.startFrame();','\tbench_.startFrame();\n const auto phaseStart=std::chrono::steady_clock::now();')
   s=replace(s,'\t\tbench_.finishFrame();','\t\tbench_.finishFrame();\n if (window_.width*window_.height>4000000) LOG(Debayer,Info) << "OspreyPhase ISP " << window_ << " us=" << std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-phaseStart).count();')
  elif f.endswith('/post_processor_jpeg.cpp'):
   s=replace(s,'\tASSERT(encoder_);','\tASSERT(encoder_);\n const auto phaseStart=std::chrono::steady_clock::now();')
   a='\tint jpeg_size = encoder_->encode(streamBuffer, exif.data(), quality);'
   s=replace(s,a,' const auto encodeStart=std::chrono::steady_clock::now();\n'+a+'\n LOG(JPEG,Info) << "OspreyPhase JPEG metadata-us=" << std::chrono::duration_cast<std::chrono::microseconds>(encodeStart-phaseStart).count() << " encode-us=" << std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-encodeStart).count();')
  else:
   a='int CameraDevice::configureStreams(camera3_stream_configuration_t *stream_list)\n{'
   s=replace(s,a,a+'\n const auto phaseStart=std::chrono::steady_clock::now();\n LOG(HAL,Info) << "OspreyPhase configure begin";')
   a='\t/* Before any configuration attempt, stop the camera. */\n\tstop();'
   s=replace(s,a,a+'\n LOG(HAL,Info) << "OspreyPhase stop us=" << std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-phaseStart).count();')
   a='\tconfig_ = std::move(config);'
   s=replace(s,a,' LOG(HAL,Info) << "OspreyPhase configured us=" << std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-phaseStart).count();\n'+a)
  (perf/('current-phases-before-'+Path(f).name)).write_bytes(original[f])
  (root/f).write_text(s)
  patch.extend(difflib.unified_diff(original[f].decode().splitlines(True),s.splitlines(True),fromfile='a/'+f,tofile='b/'+f))
 (perf/'camera-current-phases-diagnostic.patch').write_text(''.join(patch))
 env=os.environ.copy();env['PATH']=str(base/'lineage/prebuilts/build-tools/linux-x86/bin')+':'+str(base/'mesa-tools/bin')+':/usr/bin:/bin';env['PYTHONPATH']=str(base/'mesa-tools/lib/python3.13/site-packages')
 subprocess.run(['ninja','-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],env=env,check=True)
 stage=base/'camera-current-phases-stage'
 subprocess.run(['meson','install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(stage)],env=env,check=True)
 for source,dest in [('lib/libcamera.so','libcamera-current-phases.so'),('lib/libcamera-hal.so','libcamera-hal-current-phases.so')]:shutil.copyfile(stage/'vendor'/source,perf/dest)
finally:
 for f,data in original.items():(root/f).write_bytes(data)
 (perf/'camera-current-phases-source-restored.json').write_text(json.dumps({f:hashlib.sha256((root/f).read_bytes()).hexdigest() for f in files},indent=2)+'\n')
