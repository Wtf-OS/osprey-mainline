
#include <algorithm>
#include <cassert>
#include <cstddef>
#include <vector>
#define ASSERT assert
class CameraBuffer {public: class Private {public:
 long bufferLength_=4096;struct Plane {size_t size;};std::vector<Plane> planeInfo_;
 size_t jpegBufferSize(size_t maxJpegBufferSize) const;
};};
size_t CameraBuffer::Private::jpegBufferSize(size_t maxJpegBufferSize) const
{
	ASSERT(bufferLength_ >= 0);

	// The dma-buf allocation may include padding beyond the mapped BLOB plane.
	return planeInfo_.empty() ? 0 : std::min<size_t>(planeInfo_[0].size, maxJpegBufferSize);
}
int main(){CameraBuffer::Private b;assert(b.jpegBufferSize(8192)==0);
 b.planeInfo_.push_back({4000});assert(b.jpegBufferSize(8192)==4000);
 assert(b.jpegBufferSize(3000)==3000);assert(b.jpegBufferSize(0)==0);}
