from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/dma_buf_allocator.cpp');l=p.read_text().splitlines()
for i,s in enumerate(l):
 if 'exportBuffers' in s:print('\n'.join(f'{j+1}: {l[j]}' for j in range(max(0,i-8),min(len(l),i+80))))
