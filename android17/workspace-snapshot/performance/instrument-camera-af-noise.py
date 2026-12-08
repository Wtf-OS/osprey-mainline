from pathlib import Path
import difflib
root=Path('/home/debian/osprey-port/libcamera-osprey')
perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p=root/'src/libcamera/pipeline/simple/simple.cpp'
s=p.read_text()
assert 'focusSmoothGradient' not in s
(perf/'simple-before-af-noise.cpp').write_text(s)
a='    double gradient = 0, light = 0;'
b='    double gradient = 0, light = 0, focusSmoothGradient = 0;'
assert s.count(a)==1
s=s.replace(a,b)
a='            gradient += dx * dx + dy * dy;'
b='            gradient += dx * dx + dy * dy;\n            const int sx = int(y[i + 1]) + y[i + 2] + y[i + cfg.stride + 1] + y[i + cfg.stride + 2]\n                         - y[i - 2] - y[i - 1] - y[i + cfg.stride - 2] - y[i + cfg.stride - 1];\n            const int sy = int(y[i + cfg.stride]) + y[i + cfg.stride + 1] + y[i + 2 * cfg.stride] + y[i + 2 * cfg.stride + 1]\n                         - y[i - 2 * cfg.stride] - y[i - 2 * cfg.stride + 1] - y[i - cfg.stride] - y[i - cfg.stride + 1];\n            focusSmoothGradient += sx * sx + sy * sy;'
assert s.count(a)==1
s=s.replace(a,b)
a='                             << " contrast " << score;'
b='                             << " contrast " << score\n                             << " smooth-contrast " << focusSmoothGradient * count / (16 * std::max(1.0, light * light))\n                             << " mean-y " << light / std::max(1U, count)\n                             << " gradient " << gradient / std::max(1U, count);'
assert s.count(a)==1
s=s.replace(a,b)
p.write_text(s)
(perf/'camera-af-noise-diagnostic.patch').write_text(''.join(difflib.unified_diff((perf/'simple-before-af-noise.cpp').read_text().splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/pipeline/simple/simple.cpp',tofile='b/src/libcamera/pipeline/simple/simple.cpp')))
print('Added diagnostic metrics only; focus selection unchanged')
