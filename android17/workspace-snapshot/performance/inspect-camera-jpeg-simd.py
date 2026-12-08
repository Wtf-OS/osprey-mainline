from pathlib import Path
base=Path('/home/debian/osprey-port/lineage/external/libjpeg-turbo')
for rel in ['Android.bp','simd/arm/aarch32/jsimd.c','jcdctmgr.c']:
 p=base/rel
 print('\nFILE',p)
 lines=p.read_text().splitlines()
 for i,l in enumerate(lines):
  if any(k in l for k in ['WITH_SIMD','arm:', 'NEON','JDCT_ISLOW','JDCT_IFAST','JCS_RGB','optimize_coding','jsimd_can_fdct','JDCT_FLOAT']):print(i+1,l[:150])
