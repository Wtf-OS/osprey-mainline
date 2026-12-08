from pathlib import Path
import subprocess

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
p = base / 'libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp'
s = p.read_text()
assert 'Auto flash measured exposure' not in s
(perf/'simple-before-auto-flash-profile.cpp').write_text(s)
a = '                autoFlash = exposureUs * gain > 40000.0;'
assert s.count(a)==1
s = s.replace(a,a+'''
                LOG(SimplePipeline, Info) << "Auto flash measured exposure=" << exposureUs
                    << " gain=" << gain << " load=" << exposureUs * gain
                    << " decision=" << autoFlash;''')
a = '\tinfo->request->_d()->metadata().merge(metadata);'
assert s.count(a)==1
s = s.replace(a,'''\tif (sensor_->model() == "s5k3m2" && frame % 60 == 0)
\t\tLOG(SimplePipeline, Info) << "AE sample size=" << streams_[0].configuration().size
\t\t\t<< " exposure=" << metadata.get(controls::ExposureTime).value_or(0)
\t\t\t<< " gain=" << metadata.get(controls::AnalogueGain).value_or(0);
''' + a)
p.write_text(s)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
subprocess.run(['python3',str(perf/'stage-camera-parallel-nv12.py'),'camera-auto-flash-profile-hashes.json'],check=True)
