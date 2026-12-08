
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
	std::sort(sensors.begin(), sensors.end(), [](const MediaEntity *a, const MediaEntity *b) {
		if (a->name() != b->name())
			return a->name() < b->name();
		return a->id() < b->id();
	});
	auto last = std::unique(sensors.begin(), sensors.end());
	sensors.erase(last, sensors.end());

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
