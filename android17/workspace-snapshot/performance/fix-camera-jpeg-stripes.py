"""Apply the MCU-aligned parallel JPEG path; retain exact rollback snapshots."""
from pathlib import Path
import difflib

root = Path('/home/debian/osprey-port/libcamera-osprey')
perf = Path(__file__).resolve().parent
files = ['src/android/jpeg/encoder_libjpeg.cpp', 'src/android/jpeg/encoder_libjpeg.h']
before = {rel: (root/rel).read_text() for rel in files}
for rel in files:
    snapshot = perf/('jpeg-stripes-before-'+Path(rel).name)
    assert not snapshot.exists(), snapshot

parser = r'''
int prepareJpegStrip(std::span<uint8_t> bytes, unsigned int width,
                     unsigned int height, unsigned int interval)
{
    if (bytes.size() < 4 || bytes[0] != 0xff || bytes[1] != 0xd8 ||
        bytes[bytes.size() - 2] != 0xff || bytes.back() != 0xd9)
        return -EINVAL;
    bool sof = false, dri = false;
    for (size_t p = 2; p + 4 <= bytes.size();) {
        if (bytes[p] != 0xff)
            return -EINVAL;
        const unsigned int marker = bytes[p + 1];
        if (marker != 0xc0 && marker != 0xc4 && marker != 0xdb && marker != 0xdd &&
            marker != 0xda && marker != 0xfe && (marker < 0xe0 || marker > 0xef))
            return -EINVAL;
        p += 2;
        const unsigned int length = (unsigned(bytes[p]) << 8) | bytes[p + 1];
        if (length < 2 || length > bytes.size() - p)
            return -EINVAL;
        if (marker == 0xc0) {
            if (sof || length != 17 || bytes[p + 2] != 8 || bytes[p + 7] != 3 ||
                ((unsigned(bytes[p + 5]) << 8) | bytes[p + 6]) != width)
                return -EINVAL;
            sof = true;
            bytes[p + 3] = height >> 8;
            bytes[p + 4] = height & 255;
        }
        if (marker == 0xdd) {
            if (dri || length != 4 ||
                ((unsigned(bytes[p + 2]) << 8) | bytes[p + 3]) != interval)
                return -EINVAL;
            dri = true;
        }
        if (marker == 0xda) {
            if (!sof || !dri || length != 12 || p + length > bytes.size() - 2)
                return -EINVAL;
            const size_t begin = p + length;
            for (size_t i = begin; i < bytes.size() - 2; ++i) {
                if (bytes[i] == 0xff) {
                    if (i + 1 >= bytes.size() - 2 || bytes[i + 1] != 0)
                        return -EINVAL;
                    ++i;
                }
            }
            return begin;
        }
        p += length;
    }
    return -EINVAL;
}

'''

valid = r'''bool EncoderLibJpeg::validNVRaw(const std::vector<std::span<uint8_t>> &planes) const
{
    const unsigned int width = compress_.image_width, height = compress_.image_height;
    const unsigned int cw = (width + 1) / 2, ch = (height + 1) / 2;
    return width && height && planes.size() == 2 && planes[0].data() && planes[1].data() &&
           strides_[0] >= width && strides_[1] >= cw * 2 &&
           planes[0].size() >= width && planes[1].size() >= cw * 2 &&
           height - 1 <= (planes[0].size() - width) / strides_[0] &&
           ch - 1 <= (planes[1].size() - cw * 2) / strides_[1];
}

'''

parallel = r'''
int EncoderLibJpeg::encodeParallel(const std::vector<std::span<uint8_t>> &src,
                                 std::span<uint8_t> dest,
                                 std::span<const uint8_t> exifData, unsigned int quality)
{
    if (!validNVRaw(src) || dest.empty())
        return -EINVAL;
    const unsigned int width = compress_.image_width, height = compress_.image_height;
    const unsigned int bandRows = ((height + 15) / 16 + 3) / 4;
    const unsigned int bandHeight = bandRows * 16;
    const unsigned int count = (height + bandHeight - 1) / bandHeight;
    const unsigned int interval = bandRows * ((width + 15) / 16);
    if (interval > 65535 || !count || count > 4)
        return -ENOTSUP;

    struct Job {
        EncoderLibJpeg *parent;
        const std::vector<std::span<uint8_t>> *src;
        std::span<const uint8_t> exif;
        unsigned int start, height, quality, interval;
        size_t capacityLimit;
        std::unique_ptr<uint8_t[]> bytes;
        int size = -EIO, header = -EINVAL;
    };
    std::array<Job, 4> jobs{};
    const auto worker = [](void *context) -> void * {
        auto &job = *static_cast<Job *>(context);
        const EncoderLibJpeg &parent = *job.parent;
        EncoderLibJpeg encoder;
        encoder.compress_.image_width = parent.compress_.image_width;
        encoder.compress_.image_height = job.height;
        encoder.compress_.in_color_space = JCS_YCbCr;
        encoder.compress_.input_components = 3;
        jpeg_set_defaults(&encoder.compress_);
        encoder.compress_.raw_data_in = TRUE;
        encoder.compress_.restart_interval = job.interval;
        encoder.pixelFormatInfo_ = parent.pixelFormatInfo_;
        encoder.raw420_ = encoder.nv_ = true;
        encoder.nvSwap_ = parent.nvSwap_;
        encoder.limitedRange_ = parent.limitedRange_;
        encoder.strides_[0] = parent.strides_[0];
        encoder.strides_[1] = parent.strides_[1];
        const std::vector<std::span<uint8_t>> planes = {
            (*job.src)[0].subspan(size_t(job.start) * parent.strides_[0]),
            (*job.src)[1].subspan(size_t(job.start / 2) * parent.strides_[1]),
        };
        size_t capacity = std::min(job.capacityLimit,
            size_t(encoder.compress_.image_width) * job.height / 2 + 65536 + job.exif.size());
        for (;;) {
            job.bytes.reset();
            job.bytes.reset(new (std::nothrow) uint8_t[capacity]);
            if (!job.bytes) {
                job.size = -ENOMEM;
                return nullptr;
            }
            job.size = encoder.encode(planes, { job.bytes.get(), capacity }, job.exif, job.quality);
            if (job.size != -ENOSPC || capacity == job.capacityLimit)
                break;
            capacity += std::min(capacity, job.capacityLimit - capacity);
        }
        if (job.size > 0)
            job.header = prepareJpegStrip({ job.bytes.get(), size_t(job.size) },
                encoder.compress_.image_width, parent.compress_.image_height, job.interval);
        return nullptr;
    };

    std::array<pthread_t, 4> threads{};
    std::array<bool, 4> created{};
    for (unsigned int i = 0; i < count; ++i) {
        Job &job = jobs[i];
        job.parent = this;
        job.src = &src;
        job.exif = exifData;
        job.start = i * bandHeight;
        job.height = std::min(bandHeight, height - job.start);
        job.quality = quality;
        job.interval = interval;
        // shortcut: 16 MiB scratch budget; raise only after measuring memory headroom.
        job.capacityLimit = std::min(dest.size(), size_t(4 * 1024 * 1024));
        if (i + 1 < count && !pthread_create(&threads[i], nullptr, worker, &job))
            created[i] = true;
        else
            worker(&job);
    }
    for (unsigned int i = 0; i < count; ++i)
        if (created[i])
            pthread_join(threads[i], nullptr);

    if (jobs[0].size < 0 || jobs[0].header < 0)
        return -EIO;
    const size_t headerSize = jobs[0].header;
    if (headerSize + 2 > dest.size())
        return -ENOSPC;
    size_t total = headerSize + 2;
    for (unsigned int i = 0; i < count; ++i) {
        const Job &job = jobs[i];
        if (job.size < 0 || job.header < 0 || size_t(job.header) != headerSize ||
            std::memcmp(job.bytes.get(), jobs[0].bytes.get(), headerSize))
            return -EIO;
        const size_t bytes = size_t(job.size) - headerSize - 2 + (i ? 2 : 0);
        if (bytes > dest.size() - total)
            return -ENOSPC;
        total += bytes;
    }

    // Do not publish any bytes until all workers, headers and the full output size are valid.
    uint8_t *output = dest.data();
    std::memcpy(output, jobs[0].bytes.get(), headerSize);
    output += headerSize;
    for (unsigned int i = 0; i < count; ++i) {
        const Job &job = jobs[i];
        if (i) {
            *output++ = 0xff;
            *output++ = 0xd0 + (i - 1) % 8;
        }
        const size_t bytes = size_t(job.size) - headerSize - 2;
        std::memcpy(output, job.bytes.get() + headerSize, bytes);
        output += bytes;
    }
    *output++ = 0xff;
    *output = 0xd9;
    return total;
}
'''

cpp = before[files[0]]
cpp = cpp.replace('#include <chrono>', '#include <chrono>\n#include <cstring>\n#include <memory>\n#include <new>\n#include <pthread.h>')
anchor = 'constexpr uint8_t expandJpegLuma'
assert cpp.count(anchor) == 1
cpp = cpp.replace(anchor, parser+anchor)
anchor = 'int EncoderLibJpeg::compressNVRaw('
assert cpp.count(anchor) == 1
cpp = cpp.replace(anchor, valid+anchor)
a = cpp.index('\tif (!width || !height || planes.size() != 2 ||', cpp.index(anchor))
b = cpp.index('\n\n', a)
cpp = cpp[:a]+'\tif (!validNVRaw(planes))\n\t\treturn -EINVAL;'+cpp[b:]
anchor = '\tconst auto started = std::chrono::steady_clock::now();'
assert cpp.count(anchor) == 1
cpp = cpp.replace(anchor, anchor+r'''
    if (raw420_ && !compress_.restart_interval &&
        size_t(compress_.image_width) * compress_.image_height > 8000000) {
        const int result = encodeParallel(src, dest, exifData, quality);
        if (result >= 0) {
            LOG(JPEG, Info) << "JPEG parallel size=" << compress_.image_width << "x"
                << compress_.image_height << " encode-us="
                << std::chrono::duration_cast<std::chrono::microseconds>(
                    std::chrono::steady_clock::now() - started).count();
            return result;
        }
    }
''')
cpp += parallel
h = before[files[1]]
anchor = '\tint compressNVRaw(const std::vector<std::span<uint8_t>> &planes);'
assert h.count(anchor) == 1
h = h.replace(anchor, anchor+'\n\tbool validNVRaw(const std::vector<std::span<uint8_t>> &planes) const;\n\tint encodeParallel(const std::vector<std::span<uint8_t>> &src, std::span<uint8_t> dest,\n\t\t\t   std::span<const uint8_t> exifData, unsigned int quality);')
after = {files[0]: cpp, files[1]: h}
for rel in files:
    (perf/('jpeg-stripes-before-'+Path(rel).name)).write_text(before[rel])
    (root/rel).write_text(after[rel])
(perf/'camera-jpeg-stripes.patch').write_text(''.join(''.join(difflib.unified_diff(before[rel].splitlines(True), after[rel].splitlines(True), fromfile='a/'+rel, tofile='b/'+rel)) for rel in files))
print('Parallel JPEG, shared span validation and fallback applied; source patch/snapshots retained.')
