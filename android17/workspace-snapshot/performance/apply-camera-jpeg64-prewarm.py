from pathlib import Path
import json,hashlib,difflib
root=Path('/home/debian/osprey-port/libcamera-osprey');perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
files=['src/android/post_processor.h','src/android/jpeg/encoder.h','src/android/jpeg/encoder_libjpeg.h','src/android/jpeg/encoder_libjpeg.cpp','src/android/jpeg/jpeg64/jpeg64-client.h','src/android/jpeg/post_processor_jpeg.h','src/android/jpeg/post_processor_jpeg.cpp','src/android/camera_stream.cpp']
original={f:(root/f).read_bytes() for f in files};changed={}
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
for f,data in original.items():
 dest=perf/('prewarm-before-'+Path(f).name);assert not dest.exists(),dest;dest.write_bytes(data)
 s=data.decode()
 if f.endswith('/post_processor.h') or f.endswith('/encoder.h'):
  s=replace(s,'\tvirtual ~'+('PostProcessor' if f.endswith('/post_processor.h') else 'Encoder')+'() = default;', '\tvirtual ~'+('PostProcessor' if f.endswith('/post_processor.h') else 'Encoder')+'() = default;\n\n\tvirtual void start() {}\n\tvirtual void stop() {}')
 elif f.endswith('/encoder_libjpeg.h'):
  s=s.replace('#include <vector>','#include <vector>\n#include <memory>\n#include "jpeg64/jpeg64-protocol.h"\nnamespace rawabi { template<typename Request, typename Reply> class ClientT; }')
  s=replace(s,'\t~EncoderLibJpeg();','\t~EncoderLibJpeg();\n\tvoid start() override;\n\tvoid stop() override;')
  s=replace(s,'\tbool raw420_ = false;', '\tstd::unique_ptr<rawabi::ClientT<jpegabi::Request, jpegabi::Reply>> jpeg64Client_;\n\tbool raw420_ = false;')
 elif f.endswith('/encoder_libjpeg.cpp'):
  a='int EncoderLibJpeg::encode(Camera3RequestDescriptor::StreamBuffer *buffer,'
  methods="""void EncoderLibJpeg::start()
{
    if (!raw420_ || size_t(compress_.image_width) * compress_.image_height <= 4000000 ||
        access("/vendor/bin/libcamera/jpeg64_worker", X_OK))
        return;
    // Start on the existing postprocessor thread while the sensor is being configured.
    jpeg64Client_ = std::make_unique<rawabi::ClientT<jpegabi::Request, jpegabi::Reply>>();
    if (int error = jpeg64Client_->start("/vendor/bin/libcamera/jpeg64_worker")) {
        LOG(JPEG, Warning) << "JPEG64 prepare failed: " << error;
        jpeg64Client_.reset();
    }
}

void EncoderLibJpeg::stop()
{
    // Process notifications and shutdown stay on the thread that started the helper.
    jpeg64Client_.reset();
}

"""
  s=replace(s,a,methods+a)
  a='strides_[0], strides_[1], quality, nvSwap_, limitedRange_);'
  s=replace(s,a,'strides_[0], strides_[1], quality, nvSwap_, limitedRange_, jpeg64Client_.get());')
  s=replace(s,'        LOG(JPEG, Warning) << "JPEG64 fallback status=" << result;','        jpeg64Client_.reset();\n        LOG(JPEG, Warning) << "JPEG64 fallback status=" << result;')
 elif f.endswith('/jpeg64-client.h'):
  s=replace(s,'unsigned yStride, unsigned uvStride, unsigned quality, bool swapped, bool limited)','unsigned yStride, unsigned uvStride, unsigned quality, bool swapped, bool limited,\n                  rawabi::ClientT<Request, Reply> *prepared = nullptr)')
  s=replace(s,'    rawabi::ClientT<Request, Reply> client;\n    if (const int error = client.start("/vendor/bin/libcamera/jpeg64_worker")) return error;', '    rawabi::ClientT<Request, Reply> local;\n    auto &client = prepared ? *prepared : local;\n    if (!prepared)\n        if (const int error = client.start("/vendor/bin/libcamera/jpeg64_worker")) return error;')
 elif f.endswith('/post_processor_jpeg.h'):
  s=replace(s,'\tPostProcessorJpeg(CameraDevice *const device);','\tPostProcessorJpeg(CameraDevice *const device);\n\tvoid start() override;\n\tvoid stop() override;')
 elif f.endswith('/post_processor_jpeg.cpp'):
  a='int PostProcessorJpeg::generateThumbnail('
  s=replace(s,a,'void PostProcessorJpeg::start()\n{\n\tencoder_->start();\n}\n\nvoid PostProcessorJpeg::stop()\n{\n\tencoder_->stop();\n}\n\n'+a)
 else:
  a='void CameraStream::PostProcessorWorker::run()\n{\n\tMutexLocker locker(mutex_);'
  s=replace(s,a,'void CameraStream::PostProcessorWorker::run()\n{\n\tpostProcessor_->start();\n\tMutexLocker locker(mutex_);')
  a='\t\tstate_ = State::Stopped;\n\t}\n}\n\nvoid CameraStream::PostProcessorWorker::flush()'
  s=replace(s,a,'\t\tstate_ = State::Stopped;\n\t}\n\tlocker.unlock();\n\tpostProcessor_->stop();\n}\n\nvoid CameraStream::PostProcessorWorker::flush()')
 changed[f]=s
patch=[]
for f,s in changed.items():
 (root/f).write_text(s)
 patch.extend(difflib.unified_diff(original[f].decode().splitlines(True),s.splitlines(True),fromfile='a/'+f,tofile='b/'+f))
(perf/'camera-jpeg64-prewarm.patch').write_text(''.join(patch))
(perf/'camera-jpeg64-prewarm-source.json').write_text(json.dumps({f:hashlib.sha256((root/f).read_bytes()).hexdigest() for f in files},indent=2)+'\n')
