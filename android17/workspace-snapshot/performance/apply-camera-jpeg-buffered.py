"""Rejected experiment: no measured JPEG gain; not part of the production source."""
from pathlib import Path
import difflib

perf = Path(__file__).resolve().parent
p = Path('/home/debian/osprey-port/libcamera-osprey/src/android/jpeg/encoder_libjpeg.cpp')
s = p.read_text()
a = s.index('class JpegDestination')
b = s.index('\n\nconstexpr uint8_t expandJpegLuma', a)
original = s[a:b]
candidate = '''class JpegDestination : public jpeg_destination_mgr
{
public:
	explicit JpegDestination(std::span<uint8_t> buffer)
		: buffer_(buffer)
	{
		init_destination = [](j_compress_ptr cinfo) {
			auto *dest = static_cast<JpegDestination *>(cinfo->dest);
			dest->next_output_byte = dest->scratch_.data();
			dest->free_in_buffer = dest->scratch_.size();
		};
		empty_output_buffer = [](j_compress_ptr cinfo) -> boolean {
			auto *dest = static_cast<JpegDestination *>(cinfo->dest);
			dest->flush(dest->scratch_.size());
			dest->next_output_byte = dest->scratch_.data();
			dest->free_in_buffer = dest->scratch_.size();
			return TRUE;
		};
		term_destination = [](j_compress_ptr cinfo) {
			auto *dest = static_cast<JpegDestination *>(cinfo->dest);
			dest->flush(dest->scratch_.size() - dest->free_in_buffer);
		};
	}

	int size() const { return overflow_ ? -ENOSPC : written_; }

private:
	void flush(size_t count)
	{
		if (overflow_ || count > buffer_.size() - written_) {
			overflow_ = true;
			return;
		}
		// Batch bitstream stores instead of writing each byte to a HAL buffer.
		if (count)
			memcpy(buffer_.data() + written_, scratch_.data(), count);
		written_ += count;
	}

	std::span<uint8_t> buffer_;
	std::array<JOCTET, 4096> scratch_;
	size_t written_ = 0;
	bool overflow_ = false;
};
'''
assert 'spilling_' in original
assert not (perf / 'jpeg-buffered-before-manager.inc').exists(), 'One-shot script'
(perf / 'jpeg-buffered-before-manager.inc').write_text(original)
(perf / 'jpeg-buffered-manager.inc').write_text(candidate)
updated = s[:a] + candidate + s[b:]
(perf / 'camera-jpeg-buffered-rejected.patch').write_text(''.join(difflib.unified_diff(
    s.splitlines(True), updated.splitlines(True),
    fromfile='a/src/android/jpeg/encoder_libjpeg.cpp', tofile='b/src/android/jpeg/encoder_libjpeg.cpp')))
p.write_text(updated)
