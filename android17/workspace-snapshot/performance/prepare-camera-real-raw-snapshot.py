"""One-shot diagnostic patch; restore the saved source after reading the memfd."""
from pathlib import Path
import subprocess

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
source = base / 'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp'
backup = perf / 'debayer-before-real-raw-snapshot.cpp'
assert not backup.exists(), 'Do not overwrite the original source snapshot'
text = source.read_text()
backup.write_text(text)
text = text.replace('#include <algorithm>', '#include <algorithm>\n#include <atomic>\n#include <cstdio>\n#include <fcntl.h>\n#include <sys/mman.h>\n#include <unistd.h>\n#include "' + str(perf / 'raw-abi-protocol.h') + '"', 1)
marker = '\t\t\t/* DRM XRGB8888 stores B,G,R,X bytes, matching libyuv ARGB. */'
assert text.count(marker) == 1
probe = r'''
            static std::atomic_flag snapshotTaken = ATOMIC_FLAG_INIT;
            if (!conversionResult && metadata.status == FrameMetadata::FrameSuccess &&
                !ccmEnabled_ && colourBoost_ && window_.y == 0 &&
                window_.width * window_.height > 8000000) {
                const std::array<debayerFn,4> methods{
                    &DebayerCpu::debayer10P_BGBG_BGR888<true,false>,
                    &DebayerCpu::debayer10P_GRGR_BGR888<true,false>,
                    &DebayerCpu::debayer10P_GBGB_BGR888<true,false>,
                    &DebayerCpu::debayer10P_RGRG_BGR888<true,false>};
                rawabi::Request packet;
                packet.sequence = frame; packet.width = window_.width;
                packet.height = window_.height; packet.inputStride = inputConfig_.stride;
                packet.outputStride = nv12Stride_; packet.format = 1; packet.packed = 1;
                packet.inputOffset = window_.x * inputConfig_.bpp / 8;
                packet.blue = blue_; packet.green = green_; packet.red = red_;
                packet.pattern = 4;
                for (unsigned pattern=0; pattern<4; ++pattern)
                    if (debayer0_ == methods[pattern] && debayer1_ == methods[pattern^1])
                        packet.pattern = pattern;
                if (rawabi::valid(packet,in.planes()[0].size(),nv12Buffer_.size()) &&
                    !snapshotTaken.test_and_set()) {
                    const int dumpFd = memfd_create("osprey-raw-abi-snapshot",MFD_CLOEXEC|MFD_ALLOW_SEALING);
                    if (dumpFd >= 0) {
                        const auto appendSnapshot = [&](const void *data, size_t length) {
                            const auto *cursor = static_cast<const uint8_t *>(data);
                            while (length) {
                                const ssize_t count = write(dumpFd,cursor,length);
                                if (count < 0 && errno == EINTR) continue;
                                if (count <= 0) return false;
                                cursor += count; length -= count;
                            }
                            return true;
                        };
                        const std::array<uint32_t,4> header{0x33504143,sizeof(packet),
                            uint32_t(in.planes()[0].size()),uint32_t(nv12Buffer_.size())};
                        const bool dumped = appendSnapshot(header.data(),sizeof(header)) &&
                            appendSnapshot(&packet,sizeof(packet)) &&
                            appendSnapshot(in.planes()[0].data(),in.planes()[0].size()) &&
                            appendSnapshot(nv12Buffer_.data(),nv12Buffer_.size());
                        if (dumped && !fcntl(dumpFd,F_ADD_SEALS,F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)) {
                            // Retain one sealed snapshot until this diagnostic service is stopped.
                            LOG(Debayer, Info) << "Raw ABI sealed snapshot fd=" << dumpFd
                                << " raw=" << header[2] << " nv12=" << header[3]
                                << " pattern=" << packet.pattern << " offset=" << packet.inputOffset;
                        } else {
                            LOG(Debayer, Error) << "Raw ABI snapshot write/seal failed errno=" << errno;
                            close(dumpFd);
                        }
                    } else {
                        LOG(Debayer, Error) << "Raw ABI memfd failed errno=" << errno;
                    }
                }
            }
'''
source.write_text(text.replace(marker, probe + marker))
with (perf / 'build-camera-real-raw-snapshot.log').open('w') as log:
    subprocess.run([str(base / 'lineage/prebuilts/build-tools/linux-x86/bin/ninja'), '-C', str(base / 'libcamera-a16-build-arm'), '-j4', 'src/libcamera/libcamera.so'], stdout=log, stderr=subprocess.STDOUT, check=True)
    subprocess.run([str(base / 'mesa-tools/bin/meson'), 'install', '-C', str(base / 'libcamera-a16-build-arm'), '--no-rebuild', '--destdir', str(base / 'libcamera-real-raw-snapshot-stage')], stdout=log, stderr=subprocess.STDOUT, check=True)
