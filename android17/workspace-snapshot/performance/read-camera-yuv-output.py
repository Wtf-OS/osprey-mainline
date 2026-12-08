from pathlib import Path
root=Path('/home/debian/osprey-port/libcamera-osprey')
for rel in ['src/android/yuv/post_processor_yuv.cpp','src/android/camera_stream.cpp']:
 p=root/rel;lines=p.read_text().splitlines();print('\nFILE',rel)
 if rel.endswith('post_processor_yuv.cpp'):print('\n'.join(f'{i+1}: {x}' for i,x in enumerate(lines[:115])))
 else:
  for i,x in enumerate(lines):
   if any(k in x for k in ['CameraStream::configure','CameraStream::process','PostProcessorYuv','internalBuffers_','waitFor']):print('\n'.join(f'{j+1}: {lines[j]}' for j in range(max(0,i-5),min(len(lines),i+40))))
