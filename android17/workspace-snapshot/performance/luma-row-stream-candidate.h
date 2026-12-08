#include <libyuv/cpu_id.h>
#include <libyuv/scale_row.h>
#include <cassert>
#include <libyuv/scale.h>

static size_t smoothLumaScratchBytes(unsigned int width, unsigned int height, unsigned int stride)
{
    return size_t(stride) * ((width > 2 && height > 1) ? 2 : height);
}

static int smoothLumaPlane(uint8_t *destination, const uint8_t *original,
                            const uint8_t *small, uint8_t *rows,
                            unsigned int width, unsigned int height, unsigned int stride)
{
    assert(width && height);
    auto scaleRows = libyuv::ScaleRowUp2_Bilinear_Any_C;
#ifdef HAS_SCALEROWUP2_BILINEAR_NEON
    if (libyuv::TestCpuFlag(libyuv::kCpuHasNEON))
        scaleRows = libyuv::ScaleRowUp2_Bilinear_Any_NEON;
#endif
    const unsigned int halfWidth = (width + 1) / 2;
    const unsigned int halfHeight = (height + 1) / 2;
    auto blend = [&](unsigned int row, const uint8_t *filtered) {
        const size_t offset = size_t(row) * stride;
        smoothLumaRow(destination + offset, original + offset, filtered, width);
        if (destination != original && stride > width)
            memcpy(destination + offset + width, original + offset + width, stride - width);
    };
    if (width <= 2 || height == 1) {
        const int ret = libyuv::ScalePlane(small, halfWidth, halfWidth, halfHeight,
                                          rows, stride, width, height, libyuv::kFilterBilinear);
        if (ret)
            return ret;
        for (unsigned int row = 0; row < height; ++row)
            blend(row, rows + size_t(row) * stride);
        return 0;
    }
    scaleRows(small, 0, rows, 0, width);
    blend(0, rows);
    for (unsigned int row = 0; row + 1 < halfHeight; ++row) {
        scaleRows(small + size_t(row) * halfWidth, halfWidth, rows, stride, width);
        blend(row * 2 + 1, rows);
        blend(row * 2 + 2, rows + stride);
    }
    if (!(height & 1)) {
        scaleRows(small + size_t(halfHeight - 1) * halfWidth, 0, rows, 0, width);
        blend(height - 1, rows);
    }
    return 0;
}
