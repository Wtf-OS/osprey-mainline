from pathlib import Path
root=Path('/home/debian/osprey-port/lineage/external/minigbm')
for rel in ['msm.c','cros_gralloc/cros_gralloc_helpers.cc']:
 p=root/rel;print('\nFILE',rel)
 l=p.read_text().splitlines()
 for i,s in enumerate(l):
  if any(k in s for k in ['MSM_BO_CACHED','MSM_BO_WC','MSM_BO_UNCACHED','GEM_CACHE','SW_WRITE_OFTEN','CAMERA_WRITE','CAMERA_READ']):print('\n'.join(f'{j+1}: {l[j]}' for j in range(max(0,i-4),min(len(l),i+8))))
