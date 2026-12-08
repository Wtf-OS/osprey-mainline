from pathlib import Path
root=Path('/home/debian/osprey-port/lineage/external/libyuv/source')
for filename,names in [('row_neon.cc',['ARGBColorMatrixRow_NEON','ARGBToYRow_NEON','ARGBToUVRow_NEON'])]:
 p=root/filename;lines=p.read_text().splitlines()
 for name in names:
  i=next(i for i,l in enumerate(lines) if name+'(' in l)
  print('\nFUNCTION',name);print('\n'.join(f'{j+1}: {lines[j]}' for j in range(max(0,i-6),min(len(lines),i+100))))
