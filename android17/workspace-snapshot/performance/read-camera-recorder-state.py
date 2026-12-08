from pathlib import Path
base=Path('/home/debian/osprey-port/lineage')
for rel in ['frameworks/av/media/libmediaplayerservice/StagefrightRecorder.cpp','packages/apps/Camera2/src/com/android/camera/VideoModule.java']:
 p=base/rel;l=p.read_text().splitlines();print('\nFILE',rel)
 if 'Stagefright' in rel:
  for i,x in enumerate(l):
   if 'StagefrightRecorder::dump(' in x:print('\n'.join(l[i:i+70]))
 else:
  for i,x in enumerate(l):
   if 'setMaxFileSize' in x or 'maxFileSize' in x or 'mMaxVideoSize' in x:print('\n'.join(f'{j+1}: {l[j]}' for j in range(max(0,i-5),min(len(l),i+8))))
