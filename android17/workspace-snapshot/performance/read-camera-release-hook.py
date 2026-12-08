from pathlib import Path
base=Path('/home/debian/osprey-port/libcamera-osprey')
for rel in ['include/libcamera/internal/pipeline_handler.h','src/libcamera/pipeline_handler.cpp']:
 p=base/rel;l=p.read_text().splitlines();print('\nFILE',rel)
 for i,s in enumerate(l):
  if any(k in s for k in ['acquireDevice','releaseDevice']):print('\n'.join(f'{j+1}: {l[j]}' for j in range(max(0,i-3),min(len(l),i+12))))
p=base/'src/libcamera/pipeline/simple/simple.cpp';l=p.read_text().splitlines();print('\n'.join(l[435:485]))
