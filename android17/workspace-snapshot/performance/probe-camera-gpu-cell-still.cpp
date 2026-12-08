// Offscreen transfer floor only: no sensor, display-plane or ISP changes.
#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <arm_neon.h>
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <vector>


#include <EGL/eglext.h>
#include <GLES2/gl2ext.h>
#include <hardware/gralloc.h>
#include <vndk/hardware_buffer.h>
#include "cros_gralloc_handle.h"
#include "drv.h"
#include <drm_fourcc.h>
#include <linux/dma-heap.h>
#include <linux/dma-buf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstring>
#include <string>
struct NativeTarget {
    AHardwareBuffer *hardwareBuffer=nullptr;
    cros_gralloc_handle handle{};
    const gralloc_module_t *module=nullptr;
    void *mapped=MAP_FAILED;
    size_t bytes=0;
    int fd=-1;
    EGLImageKHR image=EGL_NO_IMAGE_KHR;
    PFNEGLDESTROYIMAGEKHRPROC destroyImage=nullptr;
    void init(EGLDisplay display,unsigned width,unsigned height) {
        bytes=size_t(width)*height*4;
        int heap=open("/dev/dma_heap/system",O_RDWR|O_CLOEXEC); assert(heap>=0);
        dma_heap_allocation_data allocation{}; allocation.len=size_t(width)*((height+63)&~63U)*4;allocation.fd_flags=O_RDWR|O_CLOEXEC;
        assert(ioctl(heap,DMA_HEAP_IOCTL_ALLOC,&allocation)==0);close(heap);fd=allocation.fd;
        mapped=mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);assert(mapped!=MAP_FAILED);
        handle.version=sizeof(native_handle_t);handle.numFds=1;
        handle.numInts=(sizeof(handle)-sizeof(native_handle_t))/sizeof(int)-1;
        for(auto &f:handle.fds) f=-1;
        handle.fds[0]=fd;handle.strides[0]=width*4;handle.sizes[0]=allocation.len;
        static uint64_t nextId=0xfabc1234;handle.id=nextId++;handle.width=width;handle.height=height;
        handle.format=DRM_FORMAT_ABGR8888;handle.use_flags=BO_USE_RENDERING|BO_USE_TEXTURE|BO_USE_SW_READ_OFTEN|BO_USE_SW_WRITE_OFTEN;
        handle.magic=0xABCDDCBA;handle.pixel_stride=width;handle.droid_format=HAL_PIXEL_FORMAT_RGBA_8888;
        handle.usage=GRALLOC_USAGE_SW_READ_OFTEN|GRALLOC_USAGE_SW_WRITE_OFTEN|GRALLOC_USAGE_HW_TEXTURE|GRALLOC_USAGE_HW_RENDER;
        handle.num_planes=1;handle.total_size=allocation.len;
        const hw_module_t *hw=nullptr;assert(hw_get_module(GRALLOC_HARDWARE_MODULE_ID,&hw)==0);
        module=reinterpret_cast<const gralloc_module_t*>(hw);
        int status=module->registerBuffer(module,&handle);
        std::printf("register_system_heap=%d\n",status);std::fflush(stdout);assert(status==0);
        AHardwareBuffer_Desc descriptor{};
        descriptor.width=width;descriptor.height=height;descriptor.layers=1;descriptor.stride=width;
        descriptor.format=AHARDWAREBUFFER_FORMAT_R8G8B8A8_UNORM;descriptor.usage=handle.usage;
        status=AHardwareBuffer_createFromHandle(&descriptor,&handle,AHARDWAREBUFFER_CREATE_FROM_HANDLE_METHOD_CLONE,&hardwareBuffer);
        std::printf("wrap_hardware_buffer=%d\n",status);std::fflush(stdout);assert(status==0&&hardwareBuffer);
        auto nativeClientBuffer=reinterpret_cast<PFNEGLGETNATIVECLIENTBUFFERANDROIDPROC>(eglGetProcAddress("eglGetNativeClientBufferANDROID"));
        assert(nativeClientBuffer);EGLClientBuffer client=nativeClientBuffer(hardwareBuffer);assert(client);
        auto createImage=reinterpret_cast<PFNEGLCREATEIMAGEKHRPROC>(eglGetProcAddress("eglCreateImageKHR"));
        destroyImage=reinterpret_cast<PFNEGLDESTROYIMAGEKHRPROC>(eglGetProcAddress("eglDestroyImageKHR"));
        auto bindImage=reinterpret_cast<PFNGLEGLIMAGETARGETTEXTURE2DOESPROC>(eglGetProcAddress("glEGLImageTargetTexture2DOES"));
        assert(createImage&&destroyImage&&bindImage);
        const EGLint attrs[]{EGL_IMAGE_PRESERVED_KHR,EGL_TRUE,EGL_NONE};
        image=createImage(display,EGL_NO_CONTEXT,EGL_NATIVE_BUFFER_ANDROID,client,attrs);
        std::printf("egl_native_image=%d error=0x%x\n",image!=EGL_NO_IMAGE_KHR,eglGetError());std::fflush(stdout);
        assert(image!=EGL_NO_IMAGE_KHR);bindImage(GL_TEXTURE_2D,image);assert(glGetError()==GL_NO_ERROR);
    }
    void copy(void *destination) {
        dma_buf_sync sync{};sync.flags=DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ;assert(ioctl(fd,DMA_BUF_IOCTL_SYNC,&sync)==0);
        std::memcpy(destination,mapped,bytes);
        sync.flags=DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ;assert(ioctl(fd,DMA_BUF_IOCTL_SYNC,&sync)==0);
    }
    void release(EGLDisplay display) {
        assert(destroyImage(display,image));AHardwareBuffer_release(hardwareBuffer);assert(module->unregisterBuffer(module,&handle)==0);
        assert(munmap(mapped,bytes)==0);assert(close(fd)==0);
    }
};

static GLuint shader(GLenum type, const char *source)
{
    GLuint result = glCreateShader(type);
    glShaderSource(result, 1, &source, nullptr);
    glCompileShader(result);
    GLint status = 0;
    glGetShaderiv(result, GL_COMPILE_STATUS, &status);
    if (!status) {
        char log[4096]{};
        glGetShaderInfoLog(result, sizeof(log), nullptr, log);
        std::fprintf(stderr, "%s\n", log);
    }
    assert(status);
    return result;
}

#include "raw-abi-render.h"

int main(){
 EGLDisplay display=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint major,minor;assert(eglInitialize(display,&major,&minor));
 const EGLint attributes[]{EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT_KHR,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};EGLConfig config;EGLint count;assert(eglChooseConfig(display,attributes,&config,1,&count)&&count);
 const EGLint dims[]{EGL_WIDTH,1,EGL_HEIGHT,1,EGL_NONE},version[]{EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
 EGLSurface surface=eglCreatePbufferSurface(display,config,dims);EGLContext context=eglCreateContext(display,config,EGL_NO_CONTEXT,version);assert(surface!=EGL_NO_SURFACE&&context!=EGL_NO_CONTEXT&&eglMakeCurrent(display,surface,surface,context));
 printf("renderer=%s version=%s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));fflush(stdout);
 const char *vertex="#version 300 es\nlayout(location=0) in vec2 position;void main(){gl_Position=vec4(position,0.0,1.0);}";
 const char *fragment=R"shader(#version 300 es
precision highp float;
precision highp int;
uniform highp usampler2D rawBytes;
uniform highp usampler2D lookup;
uniform ivec4 image;
layout(location=0) out vec4 yBytes;
layout(location=1) out vec4 uvBytes;
void main(){
 ivec2 p=ivec2(gl_FragCoord.xy)+1;
 ivec4 c=ivec4(texelFetch(rawBytes,p,0));
 ivec4 l=ivec4(texelFetch(rawBytes,p+ivec2(-1,0),0));
 ivec4 r=ivec4(texelFetch(rawBytes,p+ivec2(1,0),0));
 ivec4 u=ivec4(texelFetch(rawBytes,p+ivec2(0,-1),0));
 ivec4 d=ivec4(texelFetch(rawBytes,p+ivec2(0,1),0));
 ivec4 ul=ivec4(texelFetch(rawBytes,p+ivec2(-1,-1),0));
 ivec4 ur=ivec4(texelFetch(rawBytes,p+ivec2(1,-1),0));
 ivec4 dl=ivec4(texelFetch(rawBytes,p+ivec2(-1,1),0));
 ivec4 dr=ivec4(texelFetch(rawBytes,p+ivec2(1,1),0));
 ivec4 h=ivec4(l.g+c.g,c.r+r.r,l.a+c.a,c.b+r.b);
 ivec4 v=ivec4(u.b+c.b,u.a+c.a,c.r+d.r,c.g+d.g);
 ivec4 diag=ivec4(ul.a+u.a+l.a+c.a,u.b+ur.b+c.b+r.b,
                 l.g+c.g+dl.g+d.g,c.r+r.r+d.r+dr.r);
 ivec4 green=(h+v)>>2;
 h>>=1;v>>=1;diag>>=2;
 ivec4 b,g,red;
 if(image.w==0){
 b=ivec4(c.r,h.g,v.b,diag.a);
 g=ivec4(green.r,c.g,c.b,green.a);
 red=ivec4(diag.r,v.g,h.b,c.a);
 }
 else if(image.w==1){
 b=ivec4(v.r,diag.g,c.b,h.a);
 g=ivec4(c.r,green.g,green.b,c.a);
 red=ivec4(h.r,c.g,diag.b,v.a);
 }
 else if(image.w==2){
 b=ivec4(h.r,c.g,diag.b,v.a);
 g=ivec4(c.r,green.g,green.b,c.a);
 red=ivec4(v.r,diag.g,c.b,h.a);
 }
 else if(image.w==3){
 b=ivec4(diag.r,v.g,h.b,c.a);
 g=ivec4(green.r,c.g,c.b,green.a);
 red=ivec4(c.r,h.g,v.b,diag.a);
 }
 b=ivec4(texelFetch(lookup,ivec2(b.r,0),0).r,texelFetch(lookup,ivec2(b.g,0),0).r,texelFetch(lookup,ivec2(b.b,0),0).r,texelFetch(lookup,ivec2(b.a,0),0).r);
 g=ivec4(texelFetch(lookup,ivec2(g.r,0),0).g,texelFetch(lookup,ivec2(g.g,0),0).g,texelFetch(lookup,ivec2(g.b,0),0).g,texelFetch(lookup,ivec2(g.a,0),0).g);
 red=ivec4(texelFetch(lookup,ivec2(red.r,0),0).b,texelFetch(lookup,ivec2(red.g,0),0).b,texelFetch(lookup,ivec2(red.b,0),0).b,texelFetch(lookup,ivec2(red.a,0),0).b);
 vec4 bf=vec4(b),gf=vec4(g),rf=vec4(red);
 vec4 bc=clamp(floor((74.0*bf-7.0*gf-3.0*rf)/64.0),0.0,255.0);
 vec4 gc=clamp(floor((-bf+69.0*gf-4.0*rf)/64.0),0.0,255.0);
 vec4 rc=clamp(floor((-bf-7.0*gf+72.0*rf)/64.0),0.0,255.0);
 yBytes=floor((25.0*bc+129.0*gc+66.0*rc+4224.0)/256.0)/255.0;
 vec3 avg=floor((vec3(dot(bc,vec4(1)),dot(gc,vec4(1)),dot(rc,vec4(1)))+2.0)/4.0);
 vec2 uv=floor((vec2(dot(avg,vec3(112,-74,-38)),dot(avg,vec3(-18,-94,112)))+32768.0)/256.0);
 uvBytes=vec4(uv/255.0,0,1);
}
)shader";
 GLuint vs=shader(GL_VERTEX_SHADER,vertex),programs[4]{};
 GLint locations[4]{},linked=0,imageLocation=0;GLuint program=0;
 for(unsigned order=0;order<4;++order){
  std::string code=fragment;
  for(size_t at=0;(at=code.find("image.w",at))!=std::string::npos;)code.replace(at,7,std::to_string(order));
  GLuint fs=shader(GL_FRAGMENT_SHADER,code.c_str()),p=glCreateProgram();
  glAttachShader(p,vs);glAttachShader(p,fs);glLinkProgram(p);glDeleteShader(fs);
  glGetProgramiv(p,GL_LINK_STATUS,&linked);assert(linked);programs[order]=p;
  glUseProgram(p);glUniform1i(glGetUniformLocation(p,"rawBytes"),0);glUniform1i(glGetUniformLocation(p,"lookup"),1);
  locations[order]=glGetUniformLocation(p,"image");
 }
 const char *packSource=R"pack(#version 300 es
precision highp float;
precision highp int;
uniform highp sampler2D rgbPixels;
uniform highp sampler2D uvPixels;
uniform ivec4 image;
layout(location=0) out vec4 nv12Bytes;
void main(){
 ivec2 p=ivec2(gl_FragCoord.xy);
 if(p.x*4>=image.x){nv12Bytes=vec4(p.y<image.y?16.0/255.0:128.0/255.0);return;}
 if(p.y<image.y){
  vec4 a=texelFetch(rgbPixels,ivec2(p.x*2,p.y/2),0);
  vec4 b=texelFetch(rgbPixels,ivec2(p.x*2+1,p.y/2),0);
  nv12Bytes=(p.y&1)==0?vec4(a.rg,b.rg):vec4(a.ba,b.ba);
 }else{
  ivec2 q=ivec2(p.x*2,p.y-image.y);
  nv12Bytes=vec4(texelFetch(uvPixels,q,0).rg,texelFetch(uvPixels,q+ivec2(1,0),0).rg);
 }
}
)pack";
 GLuint packFs=shader(GL_FRAGMENT_SHADER,packSource),packProgram=glCreateProgram();glAttachShader(packProgram,vs);glAttachShader(packProgram,packFs);glLinkProgram(packProgram);glGetProgramiv(packProgram,GL_LINK_STATUS,&linked);assert(linked);glUseProgram(packProgram);glUniform1i(glGetUniformLocation(packProgram,"rgbPixels"),3);glUniform1i(glGetUniformLocation(packProgram,"uvPixels"),4);GLint packImageLocation=glGetUniformLocation(packProgram,"image");assert(packImageLocation>=0);
 const GLfloat vertices[]{-1,-1,1,-1,-1,1,1,1};GLuint vbo;glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,0,nullptr);glEnableVertexAttribArray(0);glDisable(GL_DITHER);
 struct Case{unsigned w,h,offset,stride,outStride;};
 const Case cases[]{{16,6,2,32,128},{24,12,5,48,128},{1272,720,5,1600,1280},{1920,1080,10,2424,1920},{4152,3120,10,5208,4224}};
 unsigned checked=0;
 for(const auto &c:cases){
  rawabi::Request q;q.width=c.w;q.height=c.h;q.inputOffset=c.offset;q.inputStride=c.stride;q.outputStride=c.outStride;q.format=1;q.packed=1;
  std::vector<uint8_t> input(size_t(q.inputStride)*q.height),actual(size_t(q.outputStride)*(q.height+q.height/2)),expected(actual.size());unsigned random=13;
  for(auto &byte:input){random=random*1664525+1013904223;byte=random>>24;}assert(rawabi::valid(q,input.size(),actual.size()));
  std::vector<uint8_t> cells(size_t(q.width/2+2)*(q.height/2+2)*4);
  auto packCells=[&]{
   const unsigned pitch=(q.width/2+2)*4;
   const uint8_t indexes[8]{0,1,2,3,5,6,7,14};
   const uint8x8_t index=vld1_u8(indexes);
   for(unsigned y=0;y<q.height;y+=2){
    const uint8_t *top=input.data()+size_t(y)*q.inputStride+q.inputOffset;
    const uint8_t *bottom=top+q.inputStride;
    uint8_t *dst=cells.data()+size_t(y/2+1)*pitch;
    dst[0]=dst[1]=top[-2];dst[2]=dst[3]=bottom[-2];
    for(unsigned x=0;x<q.width;x+=8){
     const uint8_t *a=top+x*5/4,*b=bottom+x*5/4;
     uint8x8x2_t ta{{vld1_u8(a),vld1_u8(a+2)}},tb{{vld1_u8(b),vld1_u8(b+2)}};
     uint16x4x2_t pairs=vzip_u16(vreinterpret_u16_u8(vtbl2_u8(ta,index)),vreinterpret_u16_u8(vtbl2_u8(tb,index)));
     vst1_u8(dst+4+x*2,vreinterpret_u8_u16(pairs.val[0]));
     vst1_u8(dst+12+x*2,vreinterpret_u8_u16(pairs.val[1]));
    }
    dst[pitch-4]=dst[pitch-3]=top[q.width*5/4];
    dst[pitch-2]=dst[pitch-1]=bottom[q.width*5/4];
   }
   memcpy(cells.data(),cells.data()+pitch,pitch);
   memcpy(cells.data()+size_t(q.height/2+1)*pitch,cells.data()+size_t(q.height/2)*pitch,pitch);
  };assert((q.width&7)==0);packCells();
  for(int cy=-1;cy<=int(q.height/2);++cy)for(int cx=-1;cx<=int(q.width/2);++cx)for(int k=0;k<4;++k){int y=std::clamp(cy*2,0,int(q.height)-2)+k/2,x=std::clamp(cx*2+k%2,-1,int(q.width)),group=x<0?(x-3)/4:x/4;assert(cells[(size_t(cy+1)*(q.width/2+2)+cx+1)*4+k]==input[size_t(y)*q.inputStride+q.inputOffset+group*5+x-group*4]);}
  GLuint textures[5],fbo,fboRgb;glGenTextures(5,textures);
  for(unsigned i=0;i<5;++i){glActiveTexture(GL_TEXTURE0+i);glBindTexture(GL_TEXTURE_2D,textures[i]);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);}
  glActiveTexture(GL_TEXTURE0);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8UI,q.width/2+2,q.height/2+2,0,GL_RGBA_INTEGER,GL_UNSIGNED_BYTE,cells.data());
  const unsigned nativeWidth=(q.width/2+31)&~31U,nativeStride=nativeWidth*4;
  NativeTarget yTarget,uvTarget;
  glActiveTexture(GL_TEXTURE3);yTarget.init(display,nativeWidth,q.height/2);
  glActiveTexture(GL_TEXTURE4);uvTarget.init(display,nativeWidth,q.height/2);
  glGenFramebuffers(1,&fboRgb);glBindFramebuffer(GL_FRAMEBUFFER,fboRgb);
  glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,textures[3],0);
  glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT1,GL_TEXTURE_2D,textures[4],0);
  const GLenum attachments[]{GL_COLOR_ATTACHMENT0,GL_COLOR_ATTACHMENT1};glDrawBuffers(2,attachments);
  assert(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
  (void)fbo;
  for(unsigned pattern=0;pattern<4;++pattern){
   program=programs[pattern];imageLocation=locations[pattern];q.pattern=pattern;std::array<uint8_t,256*4> lut{};
   for(unsigned i=0;i<256;++i){q.blue[i]=(i*7+pattern*17)&255;q.green[i]=(i*5+13)&255;q.red[i]=(i*3+29)&255;lut[i*4]=q.blue[i];lut[i*4+1]=q.green[i];lut[i*4+2]=q.red[i];lut[i*4+3]=255;}
   std::fill(expected.begin(),expected.begin()+size_t(q.outputStride)*q.height,16);std::fill(expected.begin()+size_t(q.outputStride)*q.height,expected.end(),128);Old scalar;
   auto cpuStart=std::chrono::steady_clock::now();rawabi::render(scalar,q,input.data(),expected.data());
   auto cpuUs=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-cpuStart).count();
   printf("cpu_reference width=%u height=%u pattern=%u us=%lld\n",q.width,q.height,pattern,(long long)cpuUs);fflush(stdout);
   glActiveTexture(GL_TEXTURE1);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8UI,256,1,0,GL_RGBA_INTEGER,GL_UNSIGNED_BYTE,lut.data());glUseProgram(program);glUniform4i(imageLocation,q.width,q.height,q.inputOffset,q.pattern);glUseProgram(packProgram);glUniform4i(packImageLocation,q.width,q.height,q.inputOffset,q.pattern);glFinish();
   const unsigned iterations=q.width>=1920?4:1;
   for(unsigned iteration=0;iteration<iterations;++iteration){
    using Clock=std::chrono::steady_clock;auto start=Clock::now();packCells();auto packedAt=Clock::now();glActiveTexture(GL_TEXTURE0);glTexSubImage2D(GL_TEXTURE_2D,0,0,0,q.width/2+2,q.height/2+2,GL_RGBA_INTEGER,GL_UNSIGNED_BYTE,cells.data());glFinish();auto uploaded=Clock::now();
    glBindFramebuffer(GL_FRAMEBUFFER,fboRgb);glViewport(0,0,q.width/2,q.height/2);glUseProgram(program);glDrawArrays(GL_TRIANGLE_STRIP,0,4);glFinish();auto rgbDone=Clock::now();
    auto rendered=rgbDone;
    dma_buf_sync sync{};sync.flags=DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ;
    assert(ioctl(yTarget.fd,DMA_BUF_IOCTL_SYNC,&sync)==0);assert(ioctl(uvTarget.fd,DMA_BUF_IOCTL_SYNC,&sync)==0);
    std::fill(actual.begin(),actual.begin()+size_t(q.outputStride)*q.height,16);
    std::fill(actual.begin()+size_t(q.outputStride)*q.height,actual.end(),128);
    for(unsigned row=0;row<q.height/2;++row){
     const uint8_t *srcY=static_cast<const uint8_t*>(yTarget.mapped)+size_t(row)*nativeStride;
     const uint8_t *srcUv=static_cast<const uint8_t*>(uvTarget.mapped)+size_t(row)*nativeStride;
     uint8_t *y0=actual.data()+size_t(row*2)*q.outputStride,*y1=y0+q.outputStride;
     uint8_t *uv=actual.data()+size_t(q.height+row)*q.outputStride;
     unsigned cell=0;
     for(;cell+8<=q.width/2;cell+=8){
      uint8x8x4_t y=vld4_u8(srcY+cell*4),c=vld4_u8(srcUv+cell*4);
      uint8x8x2_t top{{y.val[0],y.val[1]}},bottom{{y.val[2],y.val[3]}},chroma{{c.val[0],c.val[1]}};
      vst2_u8(y0+cell*2,top);vst2_u8(y1+cell*2,bottom);vst2_u8(uv+cell*2,chroma);
     }
     for(;cell<q.width/2;++cell){y0[cell*2]=srcY[cell*4];y0[cell*2+1]=srcY[cell*4+1];y1[cell*2]=srcY[cell*4+2];y1[cell*2+1]=srcY[cell*4+3];uv[cell*2]=srcUv[cell*4];uv[cell*2+1]=srcUv[cell*4+1];}
    }
    sync.flags=DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ;
    assert(ioctl(uvTarget.fd,DMA_BUF_IOCTL_SYNC,&sync)==0);assert(ioctl(yTarget.fd,DMA_BUF_IOCTL_SYNC,&sync)==0);
    auto done=Clock::now();assert(glGetError()==GL_NO_ERROR);
    auto mismatch=std::mismatch(expected.begin(),expected.end(),actual.begin());if(mismatch.first!=expected.end()){size_t i=mismatch.first-expected.begin();fprintf(stderr,"mismatch width=%u height=%u pattern=%u byte=%zu expected=%u actual=%u\n",q.width,q.height,pattern,i,*mismatch.first,actual[i]);return 2;}
    printf("raw_gpu width=%u height=%u pattern=%u iteration=%u cells_us=%lld upload_us=%lld rgb_us=%lld pack_us=%lld copy_us=%lld bytes=%zu parity=exact\n",q.width,q.height,pattern,iteration,(long long)std::chrono::duration_cast<std::chrono::microseconds>(packedAt-start).count(),(long long)std::chrono::duration_cast<std::chrono::microseconds>(uploaded-packedAt).count(),(long long)std::chrono::duration_cast<std::chrono::microseconds>(rgbDone-uploaded).count(),(long long)std::chrono::duration_cast<std::chrono::microseconds>(rendered-rgbDone).count(),(long long)std::chrono::duration_cast<std::chrono::microseconds>(done-rendered).count(),actual.size());fflush(stdout);++checked;
   }
  }
  glDeleteFramebuffers(1,&fboRgb);glDeleteTextures(5,textures);yTarget.release(display);uvTarget.release(display);
 }
 printf("RAW10 GPU parity passed frames=%u\n",checked);
 glDeleteBuffers(1,&vbo);for(auto p:programs)glDeleteProgram(p);glDeleteProgram(packProgram);glDeleteShader(packFs);glDeleteShader(vs);eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(display,context);eglDestroySurface(display,surface);eglTerminate(display);
}
