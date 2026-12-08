"""Check the actual sensor ordering/deduplication independently of allocation addresses."""
from pathlib import Path
import subprocess
import tempfile

perf=Path(__file__).resolve().parent
root=Path('/home/debian/osprey-port/libcamera-osprey')
source=(root/'src/libcamera/pipeline/simple/simple.cpp').read_text()
with tempfile.TemporaryDirectory() as directory:
    file=Path(directory)/'src/libcamera/pipeline/simple/simple.cpp'
    file.parent.mkdir(parents=True)
    file.write_bytes((perf/'camera-order-before-simple.cpp').read_bytes())
    subprocess.run(['patch','--batch','-p1','-d',directory],input=(perf/'camera-sensor-order.patch').read_bytes(),check=True)
    assert file.read_text()==source
start=source.index('\tstd::sort(sensors.begin(), sensors.end(),')
end=source.index('\n\treturn sensors;',start)
body=source[start:end]
code=r'''
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
struct MediaEntity {
 std::string label; unsigned number;
 const std::string &name()const{return label;}
 unsigned id()const{return number;}
};
static std::vector<MediaEntity*> order(std::vector<MediaEntity*> sensors){
'''+body+r'''
return sensors;
}
int main(){
 for(int allocation=0;allocation<2;allocation++) {
  MediaEntity storage[3];
  auto *front=&storage[allocation?2:0],*rear=&storage[allocation?0:2],*same=&storage[1];
  *front={"ov5648 4-0036",12};*rear={"s5k3l2 4-0010",2};*same={front->name(),13};
  std::vector<MediaEntity*> expected{front,same,rear};
  std::vector<int> input{0,1,2,3};
  MediaEntity *entries[]{front,rear,front,same};
  do {
   std::vector<MediaEntity*> sensors;
   for(auto i:input)sensors.push_back(entries[i]);
   assert(order(sensors)==expected);
  }while(std::next_permutation(input.begin(),input.end()));
  assert(order({}).empty());assert(order({rear,rear})==std::vector<MediaEntity*>{rear});
 }
 puts("Sensor order: both address layouts, all 24 permutations, duplicate pointers, name ties, empty and single camera passed");
}
'''
file=perf/'check-camera-sensor-order.cpp';file.write_text(code)
subprocess.run(['c++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(file),'-o',str(perf/'check-camera-sensor-order')],check=True)
subprocess.run([str(perf/'check-camera-sensor-order')],check=True)
