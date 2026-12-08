from pathlib import Path
import subprocess, shutil

r = Path('/home/debian/osprey-port/lineage')
w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
jni = r / 'packages/apps/Camera2/jni'
p = jni / 'jpegutil.h'
s = p.read_text()
s = s.replace('#include <cassert>', '#include <cassert>\n#include <cstring>')
old = '''    int outX = 0;
    for (int idx = plane_start; idx >= min(plane_start, plane_end) &&
                                    idx <= max(plane_start, plane_end);
         idx += stride) {
      buf_ptrs[i][outX] = plane_.data[idx];
      outX++;
    }'''
assert s.count(old) == 1
s = s.replace(old, '''    int outX = 0;
    if (stride == 1) {
      outX = plane_end - plane_start + 1;
      std::memcpy(buf_ptrs[i], plane_.data + plane_start, outX);
    } else if (stride == 2) {
      outX = (plane_end - plane_start) / 2 + 1;
      for (int x = 0; x < outX; x++) {
        buf_ptrs[i][x] = plane_.data[plane_start + 2 * x];
      }
    } else {
      for (int idx = plane_start; idx >= min(plane_start, plane_end) &&
                                      idx <= max(plane_start, plane_end);
           idx += stride) {
        buf_ptrs[i][outX++] = plane_.data[idx];
      }
    }''')
oldpad = '''    // TODO OPTIMIZE Use memset instead.
    for (; outX < padded_row_length_; outX++) {
      buf_ptrs[i][outX] = right_padding_value;
    }'''
assert s.count(oldpad) == 1
s = s.replace(oldpad, '''    std::memset(buf_ptrs[i] + outX, right_padding_value,
                padded_row_length_ - outX);''')
p.write_text(s)
source = (jni / 'jpegutil.cpp').read_text()
definitions = source[source.index('jpegutil::Transform::Transform'):source.index('int jpegutil::Compress')]
test = '#include "jpegutil.h"\nusing namespace jpegutil;\n' + definitions + r'''
int main() {
  for (int stride : {1, 2, 3}) for (int rot = 0; rot < 4; rot++) {
    const int width = 7, height = 5, rowstride = width * stride + 5;
    std::vector<unsigned char> data(height * rowstride);
    for (int y = 0; y < height; y++) for (int x = 0; x < width; x++)
      data[y * rowstride + x * stride] = y * width + x;
    Plane plane{width, height, data.data(), stride, rowstride};
    for (int crop : {0, 1}) {
      Transform t = Transform::ForCropFollowedByRotation(crop, crop, width-crop, height-crop, rot);
      RowIterator<8> rows(plane, t, 16);
      auto actual = rows.LoadAt(2);
      for (int y = 0; y < 8; y++) for (int x = 0; x < 16; x++) {
        int sx, sy;
        t.Map(x, y + 2, &sx, &sy);
        sx = min(max(sx, 0), width - 1);
        sy = min(max(sy, 0), height - 1);
        assert(actual[y][x] == data[sy * rowstride + sx * stride]);
      }
    }
  }
}
'''
t = w / 'check-camera-jpeg-rows.cpp'
t.write_text(test)
subprocess.run(['g++', '-std=c++17', '-O2', '-I' + str(jni), str(t), '-o', '/tmp/check-camera-jpeg-rows'], check=True)
subprocess.run(['/tmp/check-camera-jpeg-rows'], check=True)
target = 'out/soong/.intermediates/packages/apps/Camera2/jni/libjni_jpegutil/android_product_arm_armv8-a_cortex-a53_shared/libjni_jpegutil.so'
commands = subprocess.check_output(['prebuilts/build-tools/linux-x86/bin/ninja', '-f', 'out/combined-lineage_osprey.ninja', '-t', 'commands', target], cwd=r, text=True).splitlines()
selected = [c for c in commands if '/Camera2/jni/jpegutil' in c and ' -c ' in c] + commands[-3:]
assert len(selected) == 5, len(selected)
for c in selected:
    subprocess.run(c, cwd=r, shell=True, executable='/bin/bash', check=True)
helper = (w / 'finish-camera-jpeg-metadata.py').read_text()
exec('from pathlib import Path\nimport json, subprocess, zipfile, shutil\n' + helper[helper.index('commands = json.loads'):], {'root': r})
print('Row iterator checks passed; Camera2 rebuilt with optimized JPEG copies.')
