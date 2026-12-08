"""Build an isolated cross-ABI DMA prototype; never changes the camera tree."""
from pathlib import Path
import json
import subprocess

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
source = (base / 'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
fixture = (perf / 'check-camera-packed-lut.cpp').read_text()
engine = fixture[:fixture.index('template<bool alpha,bool ccm> void compare(')]
macros = source[source.index('#define GAMMA('):source.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer8_')]
assert macros in engine, 'Fixture must match current scalar interpolation and colour macros'
for name in ('BGBG', 'GRGR', 'GBGB', 'RGRG'):
    start = source.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer10P_' + name)
    end = source.index('\n}\n', start) + 2
    expected = source[start:end].replace('void DebayerCpu::', '__attribute__((noinline)) void Old::')
    assert expected in engine, 'Fixture must match current scalar production method'
assert 'bluePacked_' in engine
(perf / 'raw-abi-engine-generated.h').write_text('// Generated from the production-checked RAW fixture.\n#pragma once\n' + engine)
start = source.index('static constexpr int8_t colourMatrix[]')
end = source.index('\nstatic int colourToNv12(', start)
(perf / 'raw-abi-colour-generated.h').write_text('// Exact current production colour matrix and fused NV12 converter.\n#pragma once\n#include <arm_neon.h>\n' + source[start:end])
toolchain = base / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin'
commands = []
for compiler, src, target in (
    ('aarch64-linux-android35-clang++', 'raw-abi-worker.cpp', 'raw-abi-worker-arm64'),
    ('armv7a-linux-androideabi35-clang++', 'raw-abi-parent.cpp', 'raw-abi-parent-arm32'),
):
    if not (perf / src).is_file():
        continue
    command = [str(toolchain / compiler), '-std=c++20', '-O3', '-D_FILE_OFFSET_BITS=64',
               '-Wall', '-Wextra', '-Werror', '-pthread', '-static', str(perf / src), '-o', str(perf / target)]
    subprocess.run(command, check=True)
    commands.append(command)
(perf / 'camera-raw-abi-worker-build.json').write_text(json.dumps(commands, indent=2))

# The real-frame replay also tests the production Process transport.
subprocess.run(["python3", str(perf / "build-camera-raw-transport.py")], check=True)
