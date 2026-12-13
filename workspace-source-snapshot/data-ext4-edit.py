from pathlib import Path

root = Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common/rootdir/etc')
for name in ('fstab.qcom', 'fstab.full'):
    path = root / name
    lines = path.read_text().splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith('/dev/block/bootdevice/by-name/userdata'):
            fields = line.split()
            fields[2] = 'ext4'
            fields[3] = 'rw,nosuid,nodev,noatime,nodiratime,barrier=1,data=ordered'
            fields[4] = ('wait,latemount,formattable,'
                         'encryptable=/dev/block/bootdevice/by-name/metadata,'
                         'reservedsize=128M')
            lines[i] = '  '.join(fields) + '\n'
            break
    else:
        raise RuntimeError(f'userdata entry missing in {path}')
    path.write_text(''.join(lines))
