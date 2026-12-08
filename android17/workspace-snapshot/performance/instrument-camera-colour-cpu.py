from pathlib import Path
base=Path('/home/debian/osprey-port/libcamera-osprey');perf=Path(__file__).resolve().parent
p=base/'include/libcamera/internal/software_isp/benchmark.h';s=p.read_text();(perf/'benchmark-before-colour-cpu.h').write_text(s)
a='\ttimespec frameStartTime_;';assert s.count(a)==1
s=s.replace(a,a+'\n\ttimespec cpuStartTime_{};\n\tbool cpuStartValid_ = false;\n\tint64_t cpuProcessTime_ = 0;\n\tunsigned int cpuFramesMeasured_ = 0;');p.write_text(s)
p=base/'src/libcamera/software_isp/benchmark.cpp';s=p.read_text();(perf/'benchmark-before-colour-cpu.cpp').write_text(s)
a='\t\tclock_gettime(CLOCK_MONOTONIC_RAW, &frameStartTime_);';assert s.count(a)==1
s=s.replace(a,a+'\n\t\tcpuStartValid_ = clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpuStartTime_) == 0;')
a='\t\tframeProcessTime_ += timeDiff(frameEndTime, frameStartTime_);';assert s.count(a)==1
s=s.replace(a,a+'''\n        timespec cpuEndTime{};
        if (cpuStartValid_ && clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpuEndTime) == 0) {
            cpuProcessTime_ += timeDiff(cpuEndTime, cpuStartTime_);
            ++cpuFramesMeasured_;
        }''')
a='<< " us/frame";';assert s.count(a)==1
s=s.replace(a,'''<< " us/frame, cpu "
                << (cpuFramesMeasured_ ? cpuProcessTime_ / (1000 * cpuFramesMeasured_) : 0)
                << " us/frame (" << cpuFramesMeasured_ << " samples)";''');p.write_text(s)
print('Temporary ISP-main-thread CPU sampling enabled in existing benchmark.')
