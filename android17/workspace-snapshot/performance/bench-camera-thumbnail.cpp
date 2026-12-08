#include <libyuv/scale.h>
#include <chrono>
#include <cstdio>
#include <vector>
int main() {
    constexpr int width=4152, height=3120, cropHeight=2334, targetWidth=160, targetHeight=90;
    std::vector<unsigned char> source(size_t(width)*height*3/2,128);
    std::vector<unsigned char> target(targetWidth*targetHeight*3/2);
    const int y=((height-cropHeight)/2)&~1;
    for (int trial=0;trial<8;++trial) {
        const auto start=std::chrono::steady_clock::now();
        const int result=libyuv::NV12Scale(source.data()+y*width,width,
            source.data()+width*height+(y/2)*width,width,width,cropHeight,
            target.data(),targetWidth,target.data()+targetWidth*targetHeight,targetWidth,
            targetWidth,targetHeight,libyuv::kFilterBilinear);
        const auto us=std::chrono::duration_cast<std::chrono::microseconds>(
            std::chrono::steady_clock::now()-start).count();
        bool valid=result==0;
        unsigned low=255, high=0, bad=0;
        for (unsigned char value:target) { low=low<value?low:value; high=high>value?high:value; if (value!=128) ++bad; }
        std::printf("range=%u..%u nonconstant=%u result=%d first_y=%u first_uv=%u\n",low,high,bad,result,target[0],target[targetWidth*targetHeight]);
        // Integer UV interpolation rounds this constant input down by one on this ARM path.
        for (size_t i=0;i<target.size();++i)
            valid=valid && (i<size_t(targetWidth*targetHeight) ? target[i]==128 : (target[i]>=127 && target[i]<=128));
        std::printf("{\"trial\":%d,\"us\":%lld,\"valid\":%s}\n",trial,
            static_cast<long long>(us),valid?"true":"false");
        if (!valid) return 1;
    }
}
