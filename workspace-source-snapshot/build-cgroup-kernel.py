from pathlib import Path
import subprocess

root = Path('/home/debian/osprey-port/lineage')
with (root / 'out/build-lineage_osprey.ninja').open() as lines:
    for line in lines:
        if 'command = /bin/bash -c ' in line and ' zImage ) && ' in line:
            command = line.split('"(', 1)[1].split(' zImage ) && ', 1)[0] + ' zImage'
            command = command.replace('\\$$', '$').replace('\\"', '"')
            break
    else:
        raise RuntimeError('Kernel build command missing')
subprocess.run(['bash', '-c', command], cwd=root, check=True)
