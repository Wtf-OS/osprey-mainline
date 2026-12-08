"""Build the parallel full-resolution RGB-to-NV12 path."""
from pathlib import Path
import subprocess

root = Path.home() / 'osprey-port/lineage'
common = root / 'external/v4l2_codec2/common'
source = common / 'FormatConverter.cpp'
header = common / 'include/v4l2_codec2/common/FormatConverter.h'

def replace(path, before, after):
    text = path.read_text()
    if after in text:
        return
    assert text.count(before) == 1, path
    path.write_text(text.replace(before, after))

replace(header, '#include <C2Buffer.h>\n',
        '#include <C2Buffer.h>\n#include <base/threading/thread.h>\n')
replace(header, '    std::unique_ptr<uint8_t[]> mRgbScratch;\n',
        '''    std::unique_ptr<uint8_t[]> mRgbScratch;
    std::unique_ptr<::base::Thread> mRgbWorker;
''')
replace(source, '#include <android/hardware/graphics/common/1.0/types.h>\n',
        '''#include <android/hardware/graphics/common/1.0/types.h>
#include <base/bind.h>
#include <base/synchronization/waitable_event.h>
''')
replace(source,
        '''        const size_t width = mVisibleSize.width;
        const size_t chromaRowBytes = (width + 1) & ~size_t{1};
        mRgbScratch.reset(new uint8_t[(width * 5 + chromaRowBytes / 2) * kRgbBatchRows]);''',
        '''        mRgbScratch.reset(new uint8_t[static_cast<size_t>(mVisibleSize.width) * 4 *
                                     kRgbBatchRows]);''')

text = source.read_text()
start = '            ATRACE_NAME("ABGRToNV12");\n'
end = '            break;\n        }\n        default:'
first = text.index(start)
last = text.index(end, first)
parallel = '''            ATRACE_NAME("ABGRToNV12");
            const int width = mVisibleSize.width;
            const int height = mVisibleSize.height;
            const int rgbRowBytes = width * 4;
            const size_t scratchBytes = static_cast<size_t>(rgbRowBytes) * kRgbBatchRows;
            if (!mRgbWorker && width >= 640 && height >= 480) {
                mRgbWorker = std::make_unique<::base::Thread>("RgbToNv12");
                if (mRgbWorker->Start()) {
                    mRgbScratch.reset(new uint8_t[scratchBytes * 2]);
                }
            }

            // The halves start on even rows, so they write disjoint chroma as well as luma.
            auto convertRows = [&](int start, int end, uint8_t* scratch) {
                for (int y = start; y < end; y += kRgbBatchRows) {
                    const int rows = std::min(kRgbBatchRows, end - y);
                    for (int row = 0; row < rows; ++row) {
                        memcpy(scratch + row * rgbRowBytes,
                               srcRGB + (y + row) * srcStrideRGB, rgbRowBytes);
                    }
                    if (libyuv::ABGRToNV12(scratch, rgbRowBytes, dstY + y * dstStrideY,
                                          dstStrideY, dstUV + (y / 2) * dstStrideUV, dstStrideUV,
                                          width, rows) != 0) {
                        return false;
                    }
                }
                return true;
            };

            const int split = (height / 2) & ~1;
            ::base::WaitableEvent done;
            bool upperOk = false;
            const bool posted = mRgbWorker && mRgbWorker->IsRunning() &&
                    mRgbWorker->task_runner()->PostTask(
                            FROM_HERE, ::base::BindOnce(
                                    +[](decltype(convertRows)* convert, int end, uint8_t* scratch,
                                        bool* result, ::base::WaitableEvent* done) {
                                        *result = (*convert)(0, end, scratch);
                                        done->Signal();
                                    }, &convertRows, split, mRgbScratch.get(), &upperOk, &done));
            if (posted) {
                const bool lowerOk = convertRows(split, height, mRgbScratch.get() + scratchBytes);
                done.Wait();
                if (!upperOk || !lowerOk) return C2_CORRUPTED;
            } else if (!convertRows(0, height, mRgbScratch.get())) {
                return C2_CORRUPTED;
            }
'''
if parallel not in text:
    assert 'ATRACE_NAME("ReadWcRgb")' in text[first:last]
    source.write_text(text[:first] + parallel + text[last:])

# The component owns FormatConverter, whose constructor/destructor layout changed.
for part, graph in (('common', 'scrcpy-conversion'), ('components', 'scrcpy-codec2')):
    module = f'libv4l2_codec2_{part}'
    target = (f'out/soong/.intermediates/external/v4l2_codec2/{part}/{module}/'
              f'android_vendor_arm_armv8-a_cortex-a53_shared/{module}.so')
    subprocess.run(['prebuilts/build-tools/linux-x86/bin/ninja', '-f',
                    str(root.parent / f'{graph}-scoped/recipes.ninja'), '-j4', target],
                   cwd=root, check=True)
