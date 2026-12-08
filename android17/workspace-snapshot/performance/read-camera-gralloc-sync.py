from pathlib import Path
p=Path('/home/debian/osprey-port/lineage/external/minigbm/msm.c');l=p.read_text().splitlines()
for i,s in enumerate(l):
 if any(k in s for k in ['CPU_PREP','CPU_FINI','bo_invalidate','bo_flush','cpu_fini','cpu_prep','bo_map(']):print('\n'.join(f'{j+1}: {l[j]}' for j in range(max(0,i-5),min(len(l),i+40))))
p=Path('/home/debian/osprey-port/linux-mainline-osprey/drivers/gpu/drm/msm/msm_gem.c');l=p.read_text().splitlines()
for i,s in enumerate(l):
 if 'msm_gem_cpu_prep(' in s or 'msm_gem_cpu_fini(' in s: print('\n'.join(f'{j+1}: {l[j]}' for j in range(max(0,i-3),min(len(l),i+42))))
