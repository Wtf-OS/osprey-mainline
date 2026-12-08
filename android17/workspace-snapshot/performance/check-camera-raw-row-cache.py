"""Check production RAW row-cache bounds on the host; ARM tests cover NV12."""
from pathlib import Path
import subprocess
import tempfile

perf = Path(__file__).resolve().parent
source = Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/raw64')
with tempfile.TemporaryDirectory(prefix='osprey-raw-row-cache-') as directory:
    directory = Path(directory)
    for name in ('raw-abi-render.h', 'raw-abi-engine-generated.h',
                 'raw-abi-colour-generated.h', 'raw-abi-protocol.h'):
        data = (source / name).read_text()
        if name == 'raw-abi-colour-generated.h':
            assert data.count('#include <arm_neon.h>') == 1
            data = data.replace('#include <arm_neon.h>',
                                '#if defined(__ARM_NEON)\n#include <arm_neon.h>\n#endif')
        (directory / name).write_text(data)
    (directory / 'check.cpp').write_bytes((perf / 'check-camera-raw-row-cache.cpp').read_bytes())
    binary = directory / 'check'
    subprocess.run(['g++', '-std=c++20', '-O1', '-g', '-fsanitize=address,undefined',
                    '-fno-omit-frame-pointer', '-pthread', str(directory / 'check.cpp'),
                    '-o', str(binary)], check=True)
    output = subprocess.check_output([str(binary)], text=True)
    (perf / 'camera-raw-row-cache-asan.log').write_text(output)
    print(output, end='')
