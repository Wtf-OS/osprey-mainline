from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-a16-build-arm/build.ninja')
for l in p.read_text().splitlines():
 if ('libcamera-hal.so' in l and l.startswith('build ')) or ('jpeg' in l and 'LINK_ARGS' in l): print(l[:1800])
for p in [Path('/home/debian/osprey-port/libcamera-a16-build-arm/meson-logs/meson-log.txt')]:
 for l in p.read_text().splitlines():
  if 'jpeg' in l.lower():print(l[:400])
