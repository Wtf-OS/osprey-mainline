from pathlib import Path
root=Path('/home/debian/osprey-port/libcamera-osprey')
perf=Path(__file__).resolve().parent
for rel in ['src/android/camera_device.cpp','src/libcamera/software_isp/debayer_cpu.cpp','src/android/jpeg/encoder_libjpeg.cpp']:
 p=root/rel;s=p.read_text();backup=perf/(p.name+'.before-latency-probe')
 assert not backup.exists(),backup
 backup.write_text(s)
 if p.name=='camera_device.cpp':
  pairs=[('int CameraDevice::configureStreams(camera3_stream_configuration_t *stream_list)\n{','int CameraDevice::configureStreams(camera3_stream_configuration_t *stream_list)\n{\n\tLOG(HAL, Info) << "OspreyLatency configure begin";'),('\t/* Before any configuration attempt, stop the camera. */\n\tstop();','\t/* Before any configuration attempt, stop the camera. */\n\tstop();\n\tLOG(HAL, Info) << "OspreyLatency stop complete";'),('\tint ret = camera_->configure(config.get());','\tLOG(HAL, Info) << "OspreyLatency pipeline configure begin";\n\tint ret = camera_->configure(config.get());\n\tLOG(HAL, Info) << "OspreyLatency pipeline configure end ret=" << ret;'),('\tconfig_ = std::move(config);','\tLOG(HAL, Info) << "OspreyLatency configure complete";\n\tconfig_ = std::move(config);'),('\t\tret = camera_->start();','\t\tLOG(HAL, Info) << "OspreyLatency camera start begin";\n\t\tret = camera_->start();\n\t\tLOG(HAL, Info) << "OspreyLatency camera start end ret=" << ret;')]
  for a,b in pairs:
   assert s.count(a)==1,(p,a,s.count(a));s=s.replace(a,b)
 elif p.name=='debayer_cpu.cpp':
  a='\tbench_.startFrame();';assert s.count(a)==1
  s=s.replace(a,a+'\n\tif (window_.width * window_.height > 8000000)\n\t\tLOG(Debayer, Info) << "OspreyLatency ISP begin frame=" << frame;')
  a='\t\tbench_.finishFrame();';assert s.count(a)==1
  s=s.replace(a,a+'\n\t\tif (window_.width * window_.height > 8000000)\n\t\t\tLOG(Debayer, Info) << "OspreyLatency ISP end frame=" << frame;')
 else:
  s=s.replace('LOG(JPEG, Debug)', 'LOG(JPEG, Info)')
 p.write_text(s)
print('Temporary stage logging enabled, original files saved.')
