from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
s=p.read_text()
a='        map[&controls::draft::NoiseReductionMode] = ControlInfo(modes, int32_t(controls::draft::NoiseReductionModeFast));'
b=a+'\n        const Size full = sensor_->resolution();\n        map[&controls::ScalerCrop] = ControlInfo(Rectangle(full / 4), Rectangle(full), Rectangle(full));'
assert s.count(a)==1
s=s.replace(a,b)
a='\tdata->focusControls(request->controls());\n\tint ret;'
b='''\tdata->focusControls(request->controls());
	if (data->swIsp_ && (data->sensor_->model() == "s5k3m2" || data->sensor_->model() == "s5k5e2")) {
		const Size full = data->sensor_->resolution();
		Rectangle crop = request->controls().get(controls::ScalerCrop).value_or(Rectangle(full));
		crop.width = std::clamp(crop.width, full.width / 4, full.width);
		crop.height = std::clamp(crop.height, full.height / 4, full.height);
		crop.x = (full.width - crop.width) / 2;
		crop.y = (full.height - crop.height) / 2;
		request->_d()->metadata().set(controls::ScalerCrop, crop);
		// Debayer output can be a binned sensor mode; translate the active-array crop.
		const Size output = data->streams_[0].configuration().size;
		request->controls().set(controls::ScalerCrop, Rectangle(
			crop.x * output.width / full.width,
			crop.y * output.height / full.height,
			crop.width * output.width / full.width,
			crop.height * output.height / full.height));
	}
	int ret;'''
assert s.count(a)==1
s=s.replace(a,b)
p.write_text(s)
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
s=p.read_text()
a='''				memcpy(planes[0].data(), y, ySize);
				memcpy(planes.size() == 1 ? planes[0].data() + ySize : planes[1].data(), uv, uvSize);'''
b='''				uint8_t *dstY = planes[0].data();
				uint8_t *dstUV = planes.size() == 1 ? dstY + ySize : planes[1].data();
				const Rectangle full(0, 0, window_.width, window_.height);
				Rectangle crop = output->request() ?
					output->request()->controls().get(controls::ScalerCrop).value_or(full) : full;
				crop = crop.boundedTo(full);
				crop.x &= ~1; crop.y &= ~1;
				crop.width &= ~1U; crop.height &= ~1U;
				if (crop.width < 2 || crop.height < 2) {
					metadata.status = FrameMetadata::FrameError;
				} else if (crop != full) {
					ret = libyuv::NV12Scale(y + crop.y * nv12Stride_ + crop.x, nv12Stride_,
						uv + (crop.y / 2) * nv12Stride_ + crop.x, nv12Stride_,
						crop.width, crop.height, dstY, nv12Stride_, dstUV, nv12Stride_,
						window_.width, window_.height, libyuv::kFilterBilinear);
					if (ret) metadata.status = FrameMetadata::FrameError;
				} else {
					memcpy(dstY, y, ySize);
					memcpy(dstUV, uv, uvSize);
				}'''
assert s.count(a)==1
p.write_text(s.replace(a,b))
