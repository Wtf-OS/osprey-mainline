"""Stage RGB-to-NV12 writes through cacheable rows and build Codec2."""
from pathlib import Path
import subprocess

root = Path.home() / 'osprey-port/lineage'
source = root / 'external/v4l2_codec2/common/FormatConverter.cpp'
before = '''    if (mOutFormat == VideoPixelFormat::NV12) {
        mRgbScratch.reset(new uint8_t[static_cast<size_t>(mVisibleSize.width) * 4 * kRgbBatchRows]);
    }'''
after = '''    if (mOutFormat == VideoPixelFormat::NV12) {
        const size_t width = mVisibleSize.width;
        const size_t chromaRowBytes = (width + 1) & ~size_t{1};
        mRgbScratch.reset(new uint8_t[(width * 5 + chromaRowBytes / 2) * kRgbBatchRows]);
    }'''
# The chroma stride is even, so half the stride times the even batch height is exact.
before_convert = '''            const int rgbRowBytes = mVisibleSize.width * 4;
            // Read each write-combined row once. Luma and chroma both sample it from scratch.
            for (int y = 0; y < mVisibleSize.height; y += kRgbBatchRows) {
                const int rows = std::min(kRgbBatchRows, mVisibleSize.height - y);
                for (int row = 0; row < rows; ++row) {
                    memcpy(mRgbScratch.get() + row * rgbRowBytes, srcRGB + (y + row) * srcStrideRGB,
                           rgbRowBytes);
                }
                if (libyuv::ABGRToNV12(mRgbScratch.get(), rgbRowBytes, dstY + y * dstStrideY,
                                      dstStrideY, dstUV + (y / 2) * dstStrideUV, dstStrideUV,
                                      mVisibleSize.width, rows) != 0) {
                    return C2_CORRUPTED;
                }
            }'''
after_convert = '''            const int width = mVisibleSize.width;
            const int rgbRowBytes = width * 4;
            const int chromaRowBytes = (width + 1) & ~1;
            uint8_t* scratchRgb = mRgbScratch.get();
            uint8_t* scratchY = scratchRgb + rgbRowBytes * kRgbBatchRows;
            uint8_t* scratchUv = scratchY + width * kRgbBatchRows;
            for (int y = 0; y < mVisibleSize.height; y += kRgbBatchRows) {
                const int rows = std::min(kRgbBatchRows, mVisibleSize.height - y);
                {
                    ATRACE_NAME("ReadWcRgb");
                    libyuv::CopyPlane(srcRGB + y * srcStrideRGB, srcStrideRGB, scratchRgb,
                                      rgbRowBytes, rgbRowBytes, rows);
                }
                {
                    ATRACE_NAME("ConvertCachedRgb");
                    if (libyuv::ABGRToNV12(scratchRgb, rgbRowBytes, scratchY, width, scratchUv,
                                          chromaRowBytes, width, rows) != 0) {
                        return C2_CORRUPTED;
                    }
                }
                {
                    // Write contiguous rows to the write-combined encoder planes.
                    ATRACE_NAME("WriteWcNv12");
                    libyuv::CopyPlane(scratchY, width, dstY + y * dstStrideY, dstStrideY,
                                      width, rows);
                    libyuv::CopyPlane(scratchUv, chromaRowBytes, dstUV + (y / 2) * dstStrideUV,
                                      dstStrideUV, chromaRowBytes, (rows + 1) / 2);
                }
            }'''

code = source.read_text()
for original, updated in ((before, after), (before_convert, after_convert)):
    assert code.count(original) + code.count(updated) == 1
    code = code.replace(original, updated)
if code != source.read_text():
    source.write_text(code)

module = 'libv4l2_codec2_common'
target = (f'out/soong/.intermediates/external/v4l2_codec2/common/{module}/'
          f'android_vendor_arm_armv8-a_cortex-a53_shared/{module}.so')
subprocess.run(['prebuilts/build-tools/linux-x86/bin/ninja', '-f',
                str(root.parent / 'scrcpy-conversion-scoped/recipes.ninja'), '-j4', target],
               cwd=root, check=True)
