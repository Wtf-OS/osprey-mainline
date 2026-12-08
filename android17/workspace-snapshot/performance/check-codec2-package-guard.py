"""Exercise the production package guard without building or flashing an image."""
from pathlib import Path
import ast
import hashlib
import json
import tempfile

code = (Path(__file__).resolve().parent.parent / 'package.py').read_text()
ast.parse(code)
start = code.index('codec2 = root/')
block = code[start:code.index('image_inputs.update(', start)]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

with tempfile.TemporaryDirectory() as temporary:
    root = Path(temporary)
    product = root / 'product'
    base = root / 'device/motorola/msm8916-common/mainline-camera'
    entries = []
    for index in range(71):
        relative = f'lib/venus-codec2/{index}.so'
        data = str(index).encode()
        for path in (base / 'codec2-runtime' / relative, product / 'system/vendor' / relative):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        entries.append({'path': relative, 'sha256': hashlib.sha256(data).hexdigest()})
    manifest = base / 'codec2-runtime-manifest.json'
    manifest.write_text(json.dumps({'files': entries}))

    def run():
        scope = dict(Path=Path, json=json, digest=digest, root=root,
                     product=product, image_inputs={})
        exec(block, scope)
        return scope['image_inputs']

    def rejected():
        try:
            run()
        except AssertionError:
            return
        raise RuntimeError('Invalid Codec2 payload accepted')

    assert len(run()) == 71
    target = product / 'system/vendor' / entries[0]['path']
    original = target.read_bytes()
    target.write_bytes(b'stale')
    rejected()
    target.write_bytes(original)
    original_path = entries[0]['path']
    for invalid in ('../escape', entries[1]['path']):
        entries[0]['path'] = invalid
        manifest.write_text(json.dumps({'files': entries}))
        rejected()
    entries[0]['path'] = original_path
    manifest.write_text(json.dumps({'files': entries[:-1]}))
    rejected()

print('Codec2 package guard passed valid, stale, path, duplicate and incomplete cases')
