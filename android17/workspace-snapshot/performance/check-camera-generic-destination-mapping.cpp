
#include <algorithm>
#include <atomic>
#include <cassert>
#include <cerrno>
#include <cstdio>
#include <list>
#include <memory>
#include <span>
#include <thread>
#include <tuple>
#include <vector>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
static std::atomic<int> alive;
class MappedBuffer {
public:
 MappedBuffer(){alive++;}
 ~MappedBuffer(){for(auto p:maps_)assert(munmap(p.data(),p.size())==0);alive--;}
 bool isValid() const {return error_==0;}
 int error() const {return error_;}
 const auto &planes() const {return planes_;}
protected:
 int error_=0;
 std::vector<std::span<unsigned char>> maps_,planes_;
};
namespace {

class PreviewMapping final : public MappedBuffer
{
public:
	PreviewMapping(int fd, size_t length, int flags)
	{
		void *address = mmap(nullptr, length, flags, MAP_SHARED, fd, 0);
		if (address == MAP_FAILED) {
			error_ = -errno;
			return;
		}
		maps_.emplace_back(static_cast<uint8_t *>(address), length);
		planes_ = maps_;
	}
};

std::shared_ptr<PreviewMapping> previewMapping(int fd, size_t length, int flags)
{
	struct stat identity;
	if (fstat(fd, &identity) < 0)
		return {};

	/* Plane FDs can alias one GEM: share its full preview mapping. */
	if (length && identity.st_size >= static_cast<off_t>(length) &&
	    identity.st_size <= 4 * 1024 * 1024)
		length = identity.st_size;

	using Key = std::tuple<dev_t, ino_t, size_t, int>;
	using Entry = std::pair<Key, std::shared_ptr<PreviewMapping>>;
	static thread_local std::list<Entry> cache;
	const Key key{identity.st_dev, identity.st_ino, length, flags};
	auto found = std::find_if(cache.begin(), cache.end(),
				 [&](const Entry &entry) { return entry.first == key; });
	if (found != cache.end()) {
		cache.splice(cache.begin(), cache, found);
		return cache.front().second;
	}

	auto mapping = std::make_shared<PreviewMapping>(fd, length, flags);
	if (mapping->isValid()) {
		cache.emplace_front(key, mapping);
		/* Bound retained views per worker; active requests own their references. */
		if (cache.size() > 8)
			cache.pop_back();
	}
	return mapping;
}

} /* namespace */


static int create() {
 int fd=memfd_create("camera-mapping-check",0); assert(fd>=0);
 assert(ftruncate(fd,8192)==0); return fd;
}
int main() {
 std::thread worker([] {
  int fd=create();
  auto a=previewMapping(fd,4096,PROT_READ|PROT_WRITE);
  assert(a && a->isValid()); a->planes()[0][0]=17;
  auto b=previewMapping(fd,4096,PROT_READ|PROT_WRITE); assert(a==b);
  unsigned char value=0; assert(pread(fd,&value,1,0)==1 && value==17);
  int alias=dup(fd); assert(alias>=0);
  assert(previewMapping(alias,4096,PROT_READ|PROT_WRITE)==a); close(alias);
  auto size=previewMapping(fd,8192,PROT_READ|PROT_WRITE); assert(size==a);
  auto read=previewMapping(fd,4096,PROT_READ); assert(read!=a && read->planes()[0][0]==17);
  close(fd);
  int replacement=create(); assert(replacement==fd);
  auto different=previewMapping(replacement,4096,PROT_READ|PROT_WRITE);
  assert(different!=a && different->planes()[0][0]==0 && a->planes()[0][0]==17);
  close(replacement);
  errno=0; assert(!previewMapping(-1,4096,PROT_READ) && errno==EBADF);
  int bad=create();
  auto failure=previewMapping(bad,0,PROT_READ); assert(failure && !failure->isValid());
  auto retry=previewMapping(bad,4096,PROT_READ); assert(retry && retry->isValid());
  failure.reset(); close(bad);
  std::weak_ptr<PreviewMapping> evicted=a;
  b.reset(); size.reset(); read.reset(); different.reset(); retry.reset();
  for(int i=0;i<20;i++) {
   int next=create(); auto current=previewMapping(next,4096,PROT_READ|PROT_WRITE);
   assert(current && current->isValid()); close(next);
   assert(alive<=9); // Eight cached views plus the held old view.
  }
  assert(!evicted.expired() && a->planes()[0][0]==17);
  a.reset(); assert(evicted.expired() && alive==8);
 });
 worker.join(); assert(alive==0);
 int fd=create(); std::shared_ptr<PreviewMapping> first,second;
 std::thread one([&]{first=previewMapping(fd,4096,PROT_READ|PROT_WRITE);});
 std::thread two([&]{second=previewMapping(fd,4096,PROT_READ|PROT_WRITE);});
 one.join();two.join();assert(first!=second && alive==2);
 first->planes()[0][1]=31; assert(second->planes()[0][1]==31);
 first.reset();second.reset();close(fd);assert(alive==0);
 puts("Preview mapping: bytes, aliases, FD reuse, layouts, protections, failure/retry, bounded eviction and worker teardown passed");
}
