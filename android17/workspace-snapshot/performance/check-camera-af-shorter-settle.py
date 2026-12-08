from pathlib import Path
import subprocess
import tempfile

root = Path('/home/debian/osprey-port/libcamera-osprey')
text = (root / 'src/libcamera/pipeline/simple/simple.cpp').read_text()
start = text.index('    const uint64_t settleNs =', text.index('void SimpleCameraData::focusBuffer('))
end = text.index('\n    focusValidAfter_', start)
body = text[start:end]
code = '''#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
int main() {
 int cases=0;
 for (int previousPosition=0; previousPosition<=511; previousPosition++)
  for (int focusScanPosition_=0; focusScanPosition_<=511; focusScanPosition_++)
   for (bool focusSettling_ : {false,true}) {
    BODY
    const uint64_t expected=focusSettling_ ? 150000000ULL :
        std::abs(focusScanPosition_-previousPosition)>=64 ? 100000000ULL : 50000000ULL;
    assert(settleNs==expected && settleNs>=50000000ULL);
    if (focusSettling_) assert(settleNs==150000000ULL);
    cases++;
   }
 printf("%d production lens timing cases passed; final settle remains 150 ms\\n",cases);
}'''.replace('BODY', body).replace('#include <cstdio>', '#include <cstdio>\n#include <initializer_list>')
with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / 'check.cpp'
    source.write_text(code)
    binary = Path(directory) / 'check'
    subprocess.run(['g++', '-O2', '-std=c++17', str(source), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
