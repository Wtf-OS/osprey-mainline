from pathlib import Path
import difflib
import subprocess

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
p = base / 'libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp'
profile = p.read_text()
assert 'Auto flash measured exposure' in profile
assert 'values.get(V4L2_CID_ANALOGUE_GAIN).get<int32_t>() / 32.0' not in profile
(perf/'simple-auto-flash-gain-profile.cpp').write_text(profile)
before = (perf/'simple-before-auto-flash-profile.cpp').read_text()
needle = 'values.get(V4L2_CID_ANALOGUE_GAIN).get<int32_t>() / 32.0'
assert before.count(needle)==1
after = before.replace(needle,'values.get(V4L2_CID_ANALOGUE_GAIN).get<int32_t>()').replace(
    '// S5K3M2 analogue gain is Q5. ponytail: initial 40 ms exposure-load\n                // cutoff; tune against dark/bright scenes before adding a preflash AE loop.',
    '// V4L2 reports the multiplier; the driver applies Q5 only to the register.\n                // shortcut: 40 ms exposure-load cutoff; calibrate with a preflash AE loop.')
p.write_text(after)
(perf/'camera-auto-flash-gain.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/src/libcamera/pipeline/simple/simple.cpp',tofile='b/src/libcamera/pipeline/simple/simple.cpp')))
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
subprocess.run(['python3',str(perf/'stage-camera-parallel-nv12.py'),'camera-auto-flash-final-hashes.json'],check=True)
