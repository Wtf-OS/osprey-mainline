from pathlib import Path
p=Path('/home/debian/osprey-port/lineage/external/libyuv/source/row_neon.cc');l=p.read_text().splitlines()
for a,b in [(1918,1942),(2768,2817)]: print('\n'.join(l[a-1:b]))
p=Path('/home/debian/osprey-port/lineage/external/libyuv/source/row_common.cc');l=p.read_text().splitlines()
for i,s in enumerate(l):
 if 'kRgb24I601Constants' in s or 'RGBTOY' in s and i<1000:print('\n'.join(l[max(0,i-3):i+13]))
