"""Build the Codec2 RGB-to-NV12 conversion fix from the saved Soong graph."""
from pathlib import Path

root = Path.home() / 'osprey-port/lineage'
common = root / 'external/v4l2_codec2/common'
source = common / 'FormatConverter.cpp'
header = common / 'include/v4l2_codec2/common/FormatConverter.h'

old = '''    mTempPlaneU =
            std::unique_ptr<uint8_t[]>(new uint8_t[mVisibleSize.width * mVisibleSize.height / 4]);
    mTempPlaneV =
            std::unique_ptr<uint8_t[]>(new uint8_t[mVisibleSize.width * mVisibleSize.height / 4]);'''
new = '''    if (mOutFormat == VideoPixelFormat::NV12) {
        mRgbScratch.reset(new uint8_t[static_cast<size_t>(mVisibleSize.width) * 4 * kRgbBatchRows]);
    }'''
old_case = '''            // There is no libyuv function to convert ABGR to NV12. Therefore, we first convert to
            // I420 on dst-Y plane and temporary U/V plane. Then we copy U and V pixels from
            // temporary planes to dst-UV interleavedly.
            const int tempStride = mVisibleSize.width / 2;
            libyuv::ABGRToI420(srcRGB, srcStrideRGB, dstY, dstStrideY, mTempPlaneU.get(),
                               tempStride, mTempPlaneV.get(), tempStride, mVisibleSize.width,
                               mVisibleSize.height);
            libyuv::MergeUVPlane(mTempPlaneU.get(), tempStride, mTempPlaneV.get(), tempStride,
                                 dstUV, dstStrideUV, mVisibleSize.width / 2,
                                 mVisibleSize.height / 2);'''
new_case = '''            ATRACE_NAME("ABGRToNV12");
            const int rgbRowBytes = mVisibleSize.width * 4;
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
old_fields = '''    // The temporary U/V plane memory allocation for ABGR to NV12 conversion. They should be
    // allocated on initialize().
    std::unique_ptr<uint8_t[]> mTempPlaneU;
    std::unique_ptr<uint8_t[]> mTempPlaneV;'''
new_fields = '''    static constexpr int kRgbBatchRows = 16;  // Keep each batch aligned to 4:2:0 chroma rows.
    std::unique_ptr<uint8_t[]> mRgbScratch;'''

for path, replacements in ((source, [(old, new), (old_case, new_case)]),
                           (header, [(old_fields, new_fields)])):
    content = path.read_text()
    for before, after in replacements:
        assert content.count(before) + content.count(after) == 1, path
        content = content.replace(before, after)
    if content != path.read_text():
        path.write_text(content)

helper = Path(__file__).with_name('build-fix.py')
recipe = helper.read_text()
start = recipe.index('interface =')
end = recipe.index('helper =')
recipe = recipe[:start] + recipe[end:]
recipe = recipe.replace('libv4l2_codec2_components', 'libv4l2_codec2_common')
recipe = recipe.replace('scrcpy-codec2-scoped', 'scrcpy-conversion-scoped')
recipe = recipe.replace('external/v4l2_codec2/components/', 'external/v4l2_codec2/common/')
exec(compile(recipe, str(helper), 'exec'), globals())
