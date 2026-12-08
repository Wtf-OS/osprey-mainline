#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <vector>
#include <sys/mman.h>
#include <libcamera/camera_manager.h>
#include <libcamera/formats.h>
#include <libcamera/control_ids.h>
#include <libcamera/request.h>
#include <libcamera/internal/dma_buf_allocator.h>
#include <libcamera/internal/camera_manager.h>
#include <libcamera/internal/framebuffer.h>
#include <libcamera/internal/global_configuration.h>
#include <libcamera/internal/mapped_framebuffer.h>
#include "debayer_cpu.h"

using namespace libcamera;

int main()
{
    CameraManager manager;
    assert(manager._d()->configuration().option<bool>({"software_isp", "colour_boost"}).value_or(false));
    assert(manager._d()->configuration().option<bool>({"software_isp", "chroma_denoise"}).value_or(false));
    DmaBufAllocator allocator(DmaBufAllocator::DmaBufAllocatorFlag::SystemHeap);
    assert(allocator.isValid());
    assert(manager.start()==0);
    assert(!manager.cameras().empty());
    auto camera=manager.cameras().front();
    unsigned int cases = 0;
    for(int mode : {controls::draft::NoiseReductionModeFast,controls::draft::NoiseReductionModeHighQuality}) {
    for(bool cropped : {false,true}) {
    for (auto format : {formats::SBGGR10_CSI2P, formats::SGBRG10_CSI2P,
                        formats::SGRBG10_CSI2P, formats::SRGGB10_CSI2P}) {
        for (Size size : {Size(4152,3120)}) {
            DebayerCpu renderer(std::make_unique<SwStatsCpu>(manager), manager);
            StreamConfiguration input, output;
            input.size = Size(size.width + 8, size.height);
            input.pixelFormat = format;
            input.stride = input.size.width * 5 / 4;
            output.size = size;
            output.pixelFormat = formats::NV12;
            std::tie(output.stride, output.frameSize) = renderer.strideAndFrameSize(output.pixelFormat, size);
            assert(renderer.configure(input, {std::cref(output)}, false) == 0);
            std::vector<std::unique_ptr<FrameBuffer>> raw, yuv;
            assert(allocator.exportBuffers(1, {input.stride * input.size.height}, &raw) == 1);
            const unsigned int ySize = output.stride * size.height;
            const unsigned int uvSize = output.stride * ((size.height + 1) / 2);
            assert(allocator.exportBuffers(1, {ySize, uvSize}, &yuv) == 1);
            assert(yuv[0]->_d()->isCpuCached());
            MappedFrameBuffer in(raw[0].get(), MappedFrameBuffer::MapFlag::ReadWrite);
            MappedFrameBuffer out(yuv[0].get(), MappedFrameBuffer::MapFlag::ReadWrite);
            assert(in.isValid() && out.isValid());
            {
                DmaSyncer sync(raw[0]->planes()[0].fd, DmaSyncer::SyncType::Write);
                unsigned int random = 17;
                for (auto &byte : in.planes()[0]) {
                    random = random * 1664525 + 1013904223;
                    byte = random >> 24;
                }
            }
            raw[0]->_d()->metadata().status = FrameMetadata::FrameSuccess;
            DebayerParams params;
            params.gamma = 2.2;
            params.blackLevel = RGB<double>({0.01, 0.01, 0.01});
            Request request(camera.get());
            request.controls()=ControlList(controls::controls);
            request.controls().set(controls::draft::NoiseReductionMode,mode);
            assert(request.controls().get(controls::draft::NoiseReductionMode)==mode);
            if(cropped) request.controls().set(controls::ScalerCrop,Rectangle(size.width/4 & ~1U,size.height/4 & ~1U,size.width/2 & ~1U,size.height/2 & ~1U));
            yuv[0]->_d()->setRequest(&request);
            assert(renderer.start() == 0);
            const auto *stats = static_cast<const SwIspStats *>(mmap(nullptr, sizeof(SwIspStats),
                PROT_READ, MAP_SHARED, renderer.getStatsFD().get(), 0));
            assert(stats != MAP_FAILED);
            std::vector<unsigned char> expected;
            for (unsigned int attempt = 0; attempt < 4; ++attempt) {
                yuv[0]->_d()->setCpuCached(attempt & 1);
                {
                    DmaSyncer sync(yuv[0]->planes()[0].fd, DmaSyncer::SyncType::Write);
                    for (auto plane : out.planes()) std::memset(plane.data(), 0xa5, plane.size());
                }
                const auto start=std::chrono::steady_clock::now();
                renderer.process(attempt, raw[0].get(), yuv[0].get(), params);
                const auto elapsed=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
                printf("isp mode=%d crop=%d case=%u frame=%u cached=%u us=%lld\n",mode,int(cropped),cases/4,attempt,attempt&1,(long long)elapsed);fflush(stdout);
                assert(yuv[0]->metadata().status == FrameMetadata::FrameSuccess);
                assert(stats->valid == (attempt % SwStatsCpu::kStatPerNumFrames == 0));
                DmaSyncer sync(yuv[0]->planes()[0].fd, DmaSyncer::SyncType::Read);
                std::vector<unsigned char> actual;
                for (auto plane : out.planes()) actual.insert(actual.end(), plane.begin(), plane.end());
                if (attempt == 0) {
                    expected = actual;
                    uint64_t hash = 14695981039346656037ULL;
                    for (auto byte : actual) hash = (hash ^ byte) * 1099511628211ULL;
                    std::printf("case=%u hash=%016llx\n", cases / 4, static_cast<unsigned long long>(hash));
                }
                else assert(actual == expected);
                ++cases;
            }
            renderer.stop();
            yuv[0]->_d()->setRequest(nullptr);
            assert(munmap(const_cast<SwIspStats *>(stats), sizeof(SwIspStats)) == 0);
        }
    }
    }
    }
    camera.reset();
    manager.stop();
    std::printf("RAW64 cached output: %u real ISP frames equal including padding\n", cases);
}
