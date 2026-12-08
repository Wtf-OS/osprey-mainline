from pathlib import Path
import difflib
import subprocess

base = Path('/home/debian/osprey-port')
root = base / 'libcamera-osprey/src/libcamera/software_isp'
perf = Path(__file__).resolve().parent

def replace(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)

cpp = root / 'debayer_cpu.cpp'
header = root / 'debayer_cpu.h'
s, h = cpp.read_text(), header.read_text()
assert 'parallelNv12_' not in s + h
(perf / 'debayer-before-parallel.cpp').write_text(s)
(perf / 'debayer-before-parallel.h').write_text(h)
h = replace(h, '\tbool nv12Output_ = false;', '\tbool nv12Output_ = false;\n\tbool parallelNv12_ = false;')
h = replace(h, '\tMutex workPendingMutex_;', '\tint conversionError_ LIBCAMERA_TSA_GUARDED_BY(workPendingMutex_);\n\tMutex workPendingMutex_;')
s = replace(s, '\tunsigned int i;\n\n\tfor (i = 0;', '''\t// UV rows must belong to exactly one worker.
\tparallelNv12_ = nv12Output_ && linesPerThread > 0 &&
\t\t\t!(linesPerThread & 1) && !(window_.height & 1);
\tunsigned int i;

\tfor (i = 0;''')
s = replace(s, '\tdebayer_->workPendingMutex_.lock();\n\tdebayer_->workPending_ &=', '''\tint ret = 0;
\tif (debayer_->parallelNv12_) {
\t\tconst unsigned int stride = debayer_->nv12Stride_;
\t\tuint8_t *y = debayer_->nv12Buffer_.data();
\t\tuint8_t *uv = y + size_t(stride) * window.height;
\t\tret = colourToNv12(dst, debayer_->outputConfig_.stride,
\t\t\t\t   y + size_t(yStart_) * stride, stride,
\t\t\t\t   uv + size_t(yStart_ / 2) * stride, stride,
\t\t\t\t   window.width, yEnd_ - yStart_, debayer_->colourBoost_);
\t}

\tdebayer_->workPendingMutex_.lock();
\tif (ret)
\t\tdebayer_->conversionError_ = ret;
\tdebayer_->workPending_ &=''')
s = replace(s, '\tworkPending_ = (1 << threads_.size()) - 1;', '\tworkPending_ = (1 << threads_.size()) - 1;\n\tconversionError_ = 0;')
s = replace(s, '\t\t\treturn workPending_ == 0;\n\t\t});', '''\t\t\treturn workPending_ == 0;
\t\t});
\t\tif (conversionError_) {
\t\t\tmetadata.status = FrameMetadata::FrameError;
\t\t\treturn;
\t\t}''')
s = replace(s, '\t\t\tint ret = colourToNv12(rgbBuffer_.data(), outputConfig_.stride,', '\t\t\tint ret = parallelNv12_ ? 0 : colourToNv12(rgbBuffer_.data(), outputConfig_.stride,')
patch = ''
for p, old, new in [(cpp, cpp.read_text(), s), (header, header.read_text(), h)]:
    patch += ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile='a/src/libcamera/software_isp/' + p.name, tofile='b/src/libcamera/software_isp/' + p.name))
    p.write_text(new)
(perf / 'camera-parallel-nv12.patch').write_text(patch)
subprocess.run([str(base / 'lineage/prebuilts/build-tools/linux-x86/bin/ninja'), '-C', str(base / 'libcamera-a16-build-arm'), '-j4', 'src/android/libcamera-hal.so'], check=True)
