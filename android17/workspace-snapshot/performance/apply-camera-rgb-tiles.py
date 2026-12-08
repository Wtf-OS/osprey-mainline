from pathlib import Path
import difflib

root = Path('/home/debian/osprey-port/libcamera-osprey')
perf = Path(__file__).resolve().parent
cpp = root / 'src/libcamera/software_isp/debayer_cpu.cpp'
hdr = cpp.with_suffix('.h')
old, old_header = cpp.read_text(), hdr.read_text()
s, h = old, old_header

def change(before, after):
    global s
    assert s.count(before) == 1, before
    s = s.replace(before, after)

change('void process2(uint32_t frame, const uint8_t *src, uint8_t *dst);',
       'int process2(uint32_t frame, const uint8_t *src, uint8_t *dst);')
change('void process4(uint32_t frame, const uint8_t *src, uint8_t *dst);',
       'int process4(uint32_t frame, const uint8_t *src, uint8_t *dst);\n\tint convertRows(unsigned int first, unsigned int count);')
change('\tstd::vector<uint8_t> lineBuffers_[kMaxLineBuffers];',
       '\tstd::vector<uint8_t> lineBuffers_[kMaxLineBuffers];\n\tstd::vector<uint8_t> rgbRows_;')
change('\tyEnd_ = yEnd;', '''\tyEnd_ = yEnd;
	rgbRows_.resize(debayer_->nv12Output_ && yStart < yEnd ?
		debayer_->outputConfig_.stride * inputConfig.patternSize.height : 0);
	rgbRows_.shrink_to_fit();''')
a = s.index('\t/* Adjust dst for yStart_ */', s.index('void DebayerCpuThread::process('))
b = s.index('\n\tdebayer_->workPendingMutex_.lock();', a)
s = s[:a] + '''	if (debayer_->nv12Output_)
		dst = rgbRows_.data();
	else
		dst += yStart_ * debayer_->outputConfig_.stride;

	const int ret = debayer_->inputConfig_.patternSize.height == 2 ?
		process2(frame, src, dst) : process4(frame, src, dst);
''' + s[b:]

helper = '''int DebayerCpuThread::convertRows(unsigned int first, unsigned int count)
{
	if (!debayer_->nv12Output_)
		return 0;
	const size_t stride = debayer_->nv12Stride_;
	uint8_t *y = debayer_->nv12Buffer_.data() + first * stride;
	uint8_t *uv = debayer_->nv12Buffer_.data() + debayer_->window_.height * stride + (first / 2) * stride;
	return colourToNv12(rgbRows_.data(), debayer_->outputConfig_.stride,
			    y, stride, uv, stride, debayer_->window_.width, count,
			    debayer_->colourBoost_);
}

'''
change('void DebayerCpuThread::process2(', helper + 'int DebayerCpuThread::process2(')
change('void DebayerCpuThread::process4(', 'int DebayerCpuThread::process4(')
for height in [2, 4]:
    a = s.index(f'int DebayerCpuThread::process{height}(')
    b = s.index('\n}\n', a) + 2
    body = s[a:b]
    loop = f'\tfor (unsigned int y = yStart_; y < yEnd{("_" if height == 4 else "")}; y += {height}) {{'
    assert body.count(loop) == 1
    body = body.replace(loop, loop + '\n\t\tif (debayer_->nv12Output_) dst = rgbRows_.data();')
    if height == 2:
        boundary = body.rindex('\n\tif (window.y == 0 && yEnd_ == window.height) {')
        main, edge = body[:boundary], body[boundary:]
        end = '\t\tdst += outputStride;\n\t}'
        assert main.count(end) == 1 and edge.count(end) == 1
        main = main.replace(end, '\t\tdst += outputStride;\n\t\tint ret = convertRows(y, 2);\n\t\tif (ret) return ret;\n\t}')
        edge = edge.replace('{\n', '{\n\t\tif (debayer_->nv12Output_) dst = rgbRows_.data();\n', 1)
        edge = edge.replace(end, '\t\tdst += outputStride;\n\t\treturn convertRows(yEnd, 2);\n\t}')
        body = main + edge
    else:
        end = '\t\tdst += outputStride;\n\t}'
        assert body.count(end) == 1
        body = body.replace(end, '\t\tdst += outputStride;\n\t\tint ret = convertRows(y, 4);\n\t\tif (ret) return ret;\n\t}')
    body = body[:-2] + '\n\treturn 0;\n}'
    s = s[:a] + body + s[b:]
change('\t\t/* ponytail: one RGB intermediate; fuse conversion if CPU cost requires it. */\n', '')
change('\t\trgbBuffer_.resize(outputConfig_.stride * outputCfg.size.height);', '''		const size_t lumaSize = size_t(nv12Stride_) * outputCfg.size.height;
		const size_t smallLuma = size_t((outputCfg.size.width + 1) / 2) * ((outputCfg.size.height + 1) / 2);
		rgbBuffer_.resize(lumaDenoise_ ? std::min(size_t(outputConfig_.stride) * outputCfg.size.height, lumaSize + smallLuma) : 0);''')
change('nv12Output_ ? rgbBuffer_.data() : out.planes()[0].data()',
       'nv12Output_ ? nullptr : out.planes()[0].data()')
s = s.replace('rgbBuffer_', 'lumaBuffer_')
assert h.count('rgbBuffer_') == 1
h = h.replace('rgbBuffer_', 'lumaBuffer_')
for file, before, after in [(cpp, old, s), (hdr, old_header, h)]:
    backup = perf / ('rgb-tiles-before-' + file.name)
    assert not backup.exists(), 'One-shot script'
    backup.write_text(before)
patch = ''.join(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
               fromfile='a/' + str(file.relative_to(root)), tofile='b/' + str(file.relative_to(root))))
               for file, before, after in [(cpp, old, s), (hdr, old_header, h)])
(perf / 'camera-rgb-tiles.patch').write_text(patch)
cpp.write_text(s)
hdr.write_text(h)
