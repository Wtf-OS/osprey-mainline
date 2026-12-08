from pathlib import Path
import difflib, tempfile
perf=Path(__file__).resolve().parent
root=Path('/home/debian/osprey-port/lineage/frameworks/av/services/camera/libcameraservice/device3')
patch=''
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)/'lineage'
    dest=base/'frameworks/av/services/camera/libcameraservice/device3'
    dest.mkdir(parents=True)
    output=Path(tmp)/'artifacts'
    output.mkdir()
    for name, checkpoint in [('Camera3StreamInterface.h','Camera3StreamInterface-before-unlock.h'),('Camera3OutputStream.cpp','Camera3OutputStream-before-unlock.cpp')]:
        before=(perf/checkpoint).read_text()
        (dest/name).write_text(before)
        after=(root/name).read_text()
        patch+=''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/services/camera/libcameraservice/device3/'+name,tofile='b/services/camera/libcameraservice/device3/'+name))
    code=(perf/'fix-camera-jpeg-unlock.py').read_text().replace("base = Path('/home/debian/osprey-port/lineage')",'base = Path('+repr(str(base))+')').replace('perf = Path(__file__).resolve().parent','perf = Path('+repr(str(output))+')')
    exec(compile(code,'fix-camera-jpeg-unlock.py','exec'),{'__file__':str(perf/'fix-camera-jpeg-unlock.py')})
    for name in ['Camera3StreamInterface.h','Camera3OutputStream.cpp']:
        assert (dest/name).read_bytes()==(root/name).read_bytes(),name
(perf/'camera-jpeg-unlock.patch').write_text(patch)
print('Reconstruction matches both current source files; final patch saved.')
