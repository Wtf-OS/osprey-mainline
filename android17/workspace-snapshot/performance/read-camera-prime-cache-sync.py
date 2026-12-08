from pathlib import Path
p=Path('/home/debian/osprey-port/linux-mainline-osprey/drivers/gpu/drm/msm/msm_gem_prime.c');print(p.read_text()[:14000])
p=Path('/home/debian/osprey-port/lineage/external/minigbm/drv.c');l=p.read_text().splitlines()
for i,x in enumerate(l):
 if 'drv_bo_invalidate(' in x or 'drv_bo_flush_or_unmap(' in x:print('\n'.join(f'{j+1}: {l[j]}' for j in range(max(0,i-5),min(len(l),i+35))))
