from pathlib import Path

p = Path.home() / 'osprey-port/libcamera-osprey/src/android/camera_device.cpp'
text = p.read_text()
old = '            if (stream.type == CameraStream::Type::Direct)'
old = old.replace('            ', '\t\t\t')
assert text.count(old) == 1
text = text.replace(old, '\t\t\tif (stream.type == CameraStream::Type::Direct ||\n'
                         '\t\t\t    stream.type == CameraStream::Type::Internal)')
p.write_text(text)

p = Path.home() / 'osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java'
text = p.read_text()
old = '        } catch (CameraAccessException e) {\n            Log.e(TAG, "Could not abort captures in progress.");'
assert text.count(old) == 1
text = text.replace(old, '        } catch (CameraAccessException | IllegalStateException e) {\n'
                        '            Log.e(TAG, "Could not abort captures in progress.");')
p.write_text(text)
print('Internal JPEG streams can supply the shared preview buffer; closing is idempotent')
