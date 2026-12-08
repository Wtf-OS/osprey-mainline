from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');root=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');p=root/'src/libcamera/software_isp/debayer_cpu.cpp';s=p.read_text();(perf/'debayer-before-worker-profile.cpp').write_text(s)
a='''void DebayerCpuThread::process(uint32_t frame, const uint8_t *src, uint8_t *dst)
{
''';assert s.count(a)==1
s=s.replace(a,a+'''\ttimespec wallStart{}, cpuStart{};
	clock_gettime(CLOCK_MONOTONIC, &wallStart);
	const bool cpuValid = clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpuStart) == 0;
''')
a='\tdebayer_->workPendingMutex_.lock();';assert s.count(a)==1
s=s.replace(a,'''\tif (cpuValid && uint64_t(window.width) * window.height <= 2000000) {
		timespec wallEnd{}, cpuEnd{};
		clock_gettime(CLOCK_MONOTONIC, &wallEnd);
		if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpuEnd) == 0) {
			auto elapsed = [](const timespec &a, const timespec &b) {
				return (b.tv_sec - a.tv_sec) * 1000000LL + (b.tv_nsec - a.tv_nsec) / 1000;
			};
			static thread_local int64_t wallSum = 0, cpuSum = 0;
			static thread_local unsigned int count = 0;
			wallSum += elapsed(wallStart, wallEnd);
			cpuSum += elapsed(cpuStart, cpuEnd);
			if (++count == 30) {
				LOG(Debayer, Info) << "Osprey worker id=" << threadIndex_
					<< " rows=" << yEnd_ - yStart_ << " wall_us=" << wallSum / count
					<< " cpu_us=" << cpuSum / count;
				count = 0; wallSum = cpuSum = 0;
			}
		}
	}
'''+a);p.write_text(s)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
