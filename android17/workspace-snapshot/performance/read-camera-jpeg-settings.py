from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/android/jpeg/encoder_libjpeg.cpp')
lines=p.read_text().splitlines()
print('\n'.join(f'{i+1}: {l}' for i,l in enumerate(lines) if any(k in l for k in ['optimize','dct_method','arithmetic','jpeg_set_defaults','JDCT','smoothing_factor'])))
print('\n'.join(f'{i+1}: {lines[i]}' for i in range(100,175)))
