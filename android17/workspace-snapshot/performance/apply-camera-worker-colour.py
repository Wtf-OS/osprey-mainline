from pathlib import Path
import difflib

base = Path('/home/debian/osprey-port/libcamera-osprey')
perf = Path(__file__).resolve().parent
cpp = base / 'src/libcamera/software_isp/debayer_cpu.cpp'
hdr = cpp.with_suffix('.h')
old_cpp, old_hdr = cpp.read_text(), hdr.read_text()
s, h = old_cpp, old_hdr
anchor = '\tdebayer_->workPendingMutex_.lock();\n\tdebayer_->workPending_ &= ~(1 << threadIndex_);'
worker = '''
	int ret = 0;
	if (debayer_->nv12Output_ && yStart_ < yEnd_) {
		const size_t stride = debayer_->nv12Stride_;
		uint8_t *y = debayer_->nv12Buffer_.data() + yStart_ * stride;
		uint8_t *uv = debayer_->nv12Buffer_.data() + window.height * stride + (yStart_ / 2) * stride;
		// Bayer-aligned bands own complete UV rows; reuse the existing workers.
		ret = colourToNv12(dst, debayer_->outputConfig_.stride,
				   y, stride, uv, stride, window.width, yEnd_ - yStart_,
				   debayer_->colourBoost_);
	}

	debayer_->workPendingMutex_.lock();
	if (ret)
		debayer_->conversionResult_ = ret;
	debayer_->workPending_ &= ~(1 << threadIndex_);'''
assert s.count(anchor) == 1
s = s.replace(anchor, worker.lstrip('\n'))
anchor = '\tworkPending_ = (1 << threads_.size()) - 1;'
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + '\n\tconversionResult_ = 0;')
anchor = '\t{\n\t\tMutexLocker locker(workPendingMutex_);\n\t\tworkPendingCv_.wait'
assert s.count(anchor) == 1
s = s.replace(anchor, '\tint conversionResult;\n' + anchor)
anchor = '\t\t\treturn workPending_ == 0;\n\t\t});'
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + '\n\t\tconversionResult = conversionResult_;')
anchor = '''			int ret = colourToNv12(rgbBuffer_.data(), outputConfig_.stride,
						 y, nv12Stride_, uv, nv12Stride_,
						 window_.width, window_.height, colourBoost_);'''
assert s.count(anchor) == 1
s = s.replace(anchor, '\t\t\tint ret = conversionResult;')
anchor = '\tunsigned int workPending_ LIBCAMERA_TSA_GUARDED_BY(workPendingMutex_);'
assert h.count(anchor) == 1
h = h.replace(anchor, anchor + '\n\tint conversionResult_ LIBCAMERA_TSA_GUARDED_BY(workPendingMutex_);')
for file, old, new in [(cpp, old_cpp, s), (hdr, old_hdr, h)]:
    checkpoint = perf / ('worker-colour-before-' + file.name)
    assert not checkpoint.exists(), 'One-shot script: checkpoint already exists'
    checkpoint.write_text(old)
patch = ''.join(''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
    fromfile='a/' + str(file.relative_to(base)), tofile='b/' + str(file.relative_to(base))))
    for file, old, new in [(cpp, old_cpp, s), (hdr, old_hdr, h)])
(perf / 'camera-worker-colour.patch').write_text(patch)
cpp.write_text(s)
hdr.write_text(h)
print('Existing-worker colour conversion applied; rebuild and device comparison required')
