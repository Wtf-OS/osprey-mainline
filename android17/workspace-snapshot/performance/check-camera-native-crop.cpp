#include "osprey_crop.h"
#include <cassert>
#include <iostream>
using namespace libcamera;
int main() {
    const Size full(4160,3120);
    const Rectangle preview(172,480,3816,2160), photo(4,0,4152,3120);
    Rectangle applied;
    auto p=mapOspreyCrop(Rectangle(full),full,preview,Size(1272,720),applied);
    assert(p.x==0 && p.y==0 && p.width==1272 && p.height==720);
    auto f=mapOspreyCrop(Rectangle(full),full,photo,Size(4152,3120),applied);
    assert(f.x==0 && f.y==0 && f.width==4152 && f.height==3120);
    for (int zoom=1;zoom<=4;zoom++) {
        Rectangle requested(0,0,4160/zoom,3120/zoom), pa,fa;
        p=mapOspreyCrop(requested,full,preview,Size(1272,720),pa);
        f=mapOspreyCrop(requested,full,photo,Size(4152,3120),fa);
        assert(p.width && p.height && f.width && f.height);
        assert(p.x>=0 && p.y>=0 && p.x+int(p.width)<=1272 && p.y+int(p.height)<=720);
        assert(!(p.x%2) && !(p.y%2) && !(p.width%2) && !(p.height%2));
        assert(f.x>=0 && f.y>=0 && f.x+int(f.width)<=4152 && f.y+int(f.height)<=3120);
        assert(!(f.x%2) && !(f.y%2) && !(f.width%2) && !(f.height%2));
        if(zoom>1) assert(std::abs(int(pa.width)-int(fa.width))<=8);
        std::cout<<zoom<<"x preview_native="<<pa.width<<" photo_native="<<fa.width<<"\n";
    }
    p=mapOspreyCrop({},full,preview,Size(1272,720),applied);
    assert(p.width && p.height);
    p=mapOspreyCrop(Rectangle(full),full,Rectangle(9000,9000,40,40),Size(1272,720),applied);
    assert(!p.width);
    p=mapOspreyCrop(Rectangle(full),full,{},Size(1272,720),applied);
    assert(!p.width);
}
