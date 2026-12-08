"""Check the resume script without running its WSL or ADB commands."""
import ast
from pathlib import Path
import re

path = Path(__file__).with_name('resume-camera-colour-cpu.py')
tree = ast.parse(path.read_text(), filename=str(path))
function = next(node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == 'benchmark')
scope = {'re': re}
exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), 'exec'), scope)


class Log:
    def __init__(self, text):
        self.text = text

    def read_text(self, **kwargs):
        return self.text


valid = ('Debayer processed 120 frames in 4977025us, 41475 us/frame, '
         'cpu 15417 us/frame (120 samples)')
assert scope['benchmark'](Log(valid)) == {
    'wall_us_per_frame': 41475,
    'main_thread_cpu_us_per_frame': 15417,
    'cpu_samples': 120,
}
for invalid in ['', valid + '\n' + valid, valid.replace('120 samples', '0 samples'),
                valid.replace('15417', '0'), valid.replace('15417', '50000')]:
    try:
        scope['benchmark'](Log(invalid))
    except AssertionError:
        continue
    raise AssertionError('Invalid CPU measurement accepted')
print('Resume script syntax and benchmark parsing passed; no WSL/ADB command executed.')
