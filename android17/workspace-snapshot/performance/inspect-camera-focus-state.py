from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
l=p.read_text().splitlines()
for i,s in enumerate(l):
 if any(x in s for x in ['focusScore','focusBest','AfMode','focusScan','focusValid']):print(i+1,s[:180])
