from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile

root = Path('/home/debian/osprey-port/libcamera-osprey')
perf = Path(__file__).resolve().parent
files = {
    'include/libcamera/internal/software_isp/benchmark.h': 'benchmark-before-colour-cpu.h',
    'src/libcamera/software_isp/benchmark.cpp': 'benchmark-before-colour-cpu.cpp',
}

with tempfile.TemporaryDirectory() as directory:
    temporary = Path(directory)
    tree = temporary / 'libcamera'
    artifacts = temporary / 'artifacts'
    artifacts.mkdir()
    for relative, checkpoint in files.items():
        target = tree / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((perf / checkpoint).read_bytes())
    code = (perf / 'instrument-camera-colour-cpu.py').read_text()
    code = code.replace("'/home/debian/osprey-port/libcamera-osprey'", repr(str(tree)))
    code = code.replace('perf=Path(__file__).resolve().parent',
                        'perf=Path(' + repr(str(artifacts)) + ')')
    with redirect_stdout(io.StringIO()):
        exec(compile(code, 'instrument-camera-colour-cpu.py', 'exec'),
             {'__file__': str(perf / 'instrument-camera-colour-cpu.py')})
    for relative in files:
        assert (root / relative).read_bytes() == (tree / relative).read_bytes(), relative

for relative, checkpoint in files.items():
    (root / relative).write_bytes((perf / checkpoint).read_bytes())
print('Only the verified temporary CPU benchmark changes were removed.')
