from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp');l=p.read_text().splitlines()
for i,x in enumerate(l):
 if 'debayer10P_GRGR_BGR888' in x or 'debayer10P_BGBG_BGR888' in x:print('\n'.join(f'{j+1}: {l[j]}' for j in range(max(0,i-5),min(len(l),i+100))))
