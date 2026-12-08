"""Exercise the exact dataspace conversion against Android's existing constants."""
from pathlib import Path
import subprocess
import tempfile

root = Path('/home/debian/osprey-port/lineage')
source = (root/'hardware/interfaces/camera/device/3.3/default/convert.cpp').read_text()
begin = source.index('    dst->overrideDataSpace = src->data_space;')
end = source.index('    dst->v3_2.id', begin)
mapping = source[begin:end]
names = ['SRGB_LINEAR', 'SRGB', 'JFIF', 'BT601_625', 'BT601_525', 'BT709']
checks = '\n'.join(f'assert(convert(HAL_DATASPACE_{n}) == HAL_DATASPACE_V0_{n});'
                   f'assert(convert(HAL_DATASPACE_V0_{n}) == HAL_DATASPACE_V0_{n});' for n in names)
code = '''#include <cassert>
#include <system/graphics-base-v1.0.h>
int convert(int input) {
    struct { int data_space; } stream{input};
    struct { int overrideDataSpace; } output{};
    auto *src=&stream; auto *dst=&output;
''' + mapping + '''return dst->overrideDataSpace; }
int main() {
''' + checks + '''
assert(convert(HAL_DATASPACE_UNKNOWN)==HAL_DATASPACE_UNKNOWN);
assert(convert(HAL_DATASPACE_ARBITRARY)==HAL_DATASPACE_ARBITRARY);
assert(convert(0x12345678)==0x12345678);
}
'''
with tempfile.TemporaryDirectory() as temp:
    cpp=Path(temp)/'check.cpp'; binary=Path(temp)/'check'
    cpp.write_text(code)
    subprocess.run(['/usr/bin/c++','-std=c++20','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined',
                    '-I'+str(root/'system/core/libsystem/include'),str(cpp),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
print('Six legacy mappings, six V0 values and three passthrough values passed.')
