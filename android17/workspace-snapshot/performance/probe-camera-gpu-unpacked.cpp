// Offscreen transfer floor only: no sensor, display-plane or ISP changes.
#include <EGL/egl.h>
#include <GLES3/gl3.h>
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
        handle.id=0xfabc1234;handle.width=width;handle.height=height;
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
// width, height, byte offset within input row, Bayer order.
uniform ivec4 image;
layout(location=0) out uvec4 rgbBytes;

int raw(int x,int y){return int(texelFetch(rawBytes,ivec2(x+image.z,y),0).r);}

ivec3 colour(int x, int y)
{
    int up = y == 0 ? 1 : y - 1;
    int down = y + 1 < image.y ? y + 1 : image.y - 2;
    int type = image.w ^ (y & 1) ^ ((x & 1) << 1);
    int centre = raw(x, y);
    int horizontal = raw(x - 1, y) + raw(x + 1, y);
    int vertical = raw(x, up) + raw(x, down);
    ivec3 bgr;
    if (type == 0 || type == 3) {
        int diagonal = raw(x - 1, up) + raw(x + 1, up) +
                       raw(x - 1, down) + raw(x + 1, down);
        bgr = type == 0 ? ivec3(centre, (horizontal + vertical) / 4, diagonal / 4)
                        : ivec3(diagonal / 4, (horizontal + vertical) / 4, centre);
    } else {
        bgr = type == 1 ? ivec3(vertical / 2, centre, horizontal / 2)
                        : ivec3(horizontal / 2, centre, vertical / 2);
    }
    bgr = ivec3(texelFetch(lookup, ivec2(bgr.x, 0), 0).r,
                texelFetch(lookup, ivec2(bgr.y, 0), 0).g,
                texelFetch(lookup, ivec2(bgr.z, 0), 0).b);
    return clamp(ivec3(74*bgr.x - 7*bgr.y - 3*bgr.z,
                       -bgr.x + 69*bgr.y - 4*bgr.z,
                       -bgr.x - 7*bgr.y + 72*bgr.z) / 64, ivec3(0), ivec3(255));
}

void main(){ivec2 position=ivec2(gl_FragCoord.xy);rgbBytes=uvec4(colour(position.x,position.y),255);}
)shader";
 GLuint vs=shader(GL_VERTEX_SHADER,vertex),fs=shader(GL_FRAGMENT_SHADER,fragment),program=glCreateProgram();glAttachShader(program,vs);glAttachShader(program,fs);glLinkProgram(program);GLint linked=0;glGetProgramiv(program,GL_LINK_STATUS,&linked);
 if(!linked){char log[4096]{};glGetProgramInfoLog(program,sizeof(log),nullptr,log);fprintf(stderr,"%s\n",log);}assert(linked);glUseProgram(program);glUniform1i(glGetUniformLocation(program,"rawBytes"),0);glUniform1i(glGetUniformLocation(program,"lookup"),1);GLint imageLocation=glGetUniformLocation(program,"image");assert(imageLocation>=0);
 const char *packSource=R"pack(#version 300 es
precision highp float;
precision highp int;
uniform highp usampler2D rgbPixels;
uniform ivec4 image;
layout(location=0) out vec4 nv12Bytes;
ivec3 colour(int x,int y){return ivec3(texelFetch(rgbPixels,ivec2(x,y),0).rgb);}

int luma(ivec3 bgr)
{
    return (25*bgr.x + 129*bgr.y + 66*bgr.z + 0x1080) >> 8;
}

ivec2 chroma(int x, int y)
{
    ivec3 average = (colour(x,y) + colour(x+1,y) + colour(x,y+1) +
                     colour(x+1,y+1) + ivec3(2)) / 4;
    return ivec2(112*average.x - 74*average.y - 38*average.z + 0x8000,
                  112*average.z - 94*average.y - 18*average.x + 0x8000) >> 8;
}

void main()
{
    ivec2 position = ivec2(gl_FragCoord.xy);
    int first = position.x * 4;
    ivec4 result;
    for (int component = 0; component < 4; ++component) {
        int x = first + component;
        if (x >= image.x) {
            result[component] = position.y < image.y ? 16 : 128;
        } else if (position.y < image.y) {
            result[component] = luma(colour(x, position.y));
        } else {
            ivec2 uv = chroma(x & ~1, (position.y - image.y) * 2);
            result[component] = uv[x & 1];
        }
    }
    nv12Bytes = vec4(result) / 255.0;
}
)pack";
 GLuint packFs=shader(GL_FRAGMENT_SHADER,packSource),packProgram=glCreateProgram();glAttachShader(packProgram,vs);glAttachShader(packProgram,packFs);glLinkProgram(packProgram);glGetProgramiv(packProgram,GL_LINK_STATUS,&linked);assert(linked);glUseProgram(packProgram);glUniform1i(glGetUniformLocation(packProgram,"rgbPixels"),3);GLint packImageLocation=glGetUniformLocation(packProgram,"image");assert(packImageLocation>=0);
 const GLfloat vertices[]{-1,-1,1,-1,-1,1,1,1};GLuint vbo;glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,0,nullptr);glEnableVertexAttribArray(0);glDisable(GL_DITHER);glPixelStorei(GL_UNPACK_ALIGNMENT,1);
 struct Case{unsigned w,h,offset,stride,outStride;};
 const Case cases[]{{16,6,2,32,128},{24,12,5,48,128},{1272,720,5,1600,1280},{1920,1080,10,2424,1920}};
 unsigned checked=0;
 for(const auto &c:cases){
  rawabi::Request q;q.width=c.w;q.height=c.h;q.inputOffset=c.offset;q.inputStride=c.stride;q.outputStride=c.outStride;q.format=1;q.packed=1;
  std::vector<uint8_t> input(size_t(q.inputStride)*q.height),actual(size_t(q.outputStride)*(q.height+q.height/2)),expected(actual.size());unsigned random=13;
  for(auto &byte:input){random=random*1664525+1013904223;byte=random>>24;}assert(rawabi::valid(q,input.size(),actual.size()));
  std::vector<uint8_t> raw8(size_t(q.width+2)*q.height);
  auto unpackRaw=[&]{for(unsigned row=0;row<q.height;++row){auto *dst=raw8.data()+size_t(row)*(q.width+2);const auto *src=input.data()+size_t(row)*q.inputStride;dst[0]=src[q.inputOffset-2];for(unsigned x=0;x<q.width;x+=4)memcpy(dst+1+x,src+q.inputOffset+(x/4)*5,4);dst[q.width+1]=src[q.inputOffset+q.width*5/4];}};
  unpackRaw();
  GLuint textures[4],fbo,fboRgb;glGenTextures(4,textures);
  for(unsigned i=0;i<4;++i){glActiveTexture(GL_TEXTURE0+i);glBindTexture(GL_TEXTURE_2D,textures[i]);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);}
  glActiveTexture(GL_TEXTURE0);glTexImage2D(GL_TEXTURE_2D,0,GL_R8UI,q.width+2,q.height,0,GL_RED_INTEGER,GL_UNSIGNED_BYTE,raw8.data());
  glActiveTexture(GL_TEXTURE2);NativeTarget target;target.init(display,q.outputStride/4,q.height+q.height/2);
  glActiveTexture(GL_TEXTURE3);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8UI,q.width,q.height,0,GL_RGBA_INTEGER,GL_UNSIGNED_BYTE,nullptr);glGenFramebuffers(1,&fboRgb);glBindFramebuffer(GL_FRAMEBUFFER,fboRgb);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,textures[3],0);assert(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
  glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,textures[2],0);assert(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);glViewport(0,0,q.outputStride/4,q.height+q.height/2);
  for(unsigned pattern=0;pattern<4;++pattern){
   q.pattern=pattern;std::array<uint8_t,256*4> lut{};
   for(unsigned i=0;i<256;++i){q.blue[i]=(i*7+pattern*17)&255;q.green[i]=(i*5+13)&255;q.red[i]=(i*3+29)&255;lut[i*4]=q.blue[i];lut[i*4+1]=q.green[i];lut[i*4+2]=q.red[i];lut[i*4+3]=255;}
   std::fill(expected.begin(),expected.begin()+size_t(q.outputStride)*q.height,16);std::fill(expected.begin()+size_t(q.outputStride)*q.height,expected.end(),128);Old scalar;rawabi::render(scalar,q,input.data(),expected.data());
   glActiveTexture(GL_TEXTURE1);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8UI,256,1,0,GL_RGBA_INTEGER,GL_UNSIGNED_BYTE,lut.data());glUseProgram(program);glUniform4i(imageLocation,q.width,q.height,1,q.pattern);glUseProgram(packProgram);glUniform4i(packImageLocation,q.width,q.height,q.inputOffset,q.pattern);glFinish();
   const unsigned iterations=q.width==1920?8:1;
   for(unsigned iteration=0;iteration<iterations;++iteration){
    using Clock=std::chrono::steady_clock;auto start=Clock::now();unpackRaw();auto unpackedAt=Clock::now();glActiveTexture(GL_TEXTURE0);glTexSubImage2D(GL_TEXTURE_2D,0,0,0,q.width+2,q.height,GL_RED_INTEGER,GL_UNSIGNED_BYTE,raw8.data());glFinish();auto uploaded=Clock::now();
    glBindFramebuffer(GL_FRAMEBUFFER,fboRgb);glViewport(0,0,q.width,q.height);glUseProgram(program);glDrawArrays(GL_TRIANGLE_STRIP,0,4);glFinish();auto rgbDone=Clock::now();
    glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,q.outputStride/4,q.height+q.height/2);glUseProgram(packProgram);glDrawArrays(GL_TRIANGLE_STRIP,0,4);glFinish();auto rendered=Clock::now();target.copy(actual.data());auto done=Clock::now();assert(glGetError()==GL_NO_ERROR);
    auto mismatch=std::mismatch(expected.begin(),expected.end(),actual.begin());if(mismatch.first!=expected.end()){size_t i=mismatch.first-expected.begin();fprintf(stderr,"mismatch width=%u height=%u pattern=%u byte=%zu expected=%u actual=%u\n",q.width,q.height,pattern,i,*mismatch.first,actual[i]);return 2;}
    printf("raw_gpu width=%u height=%u pattern=%u iteration=%u unpack_us=%lld upload_us=%lld rgb_us=%lld pack_us=%lld copy_us=%lld bytes=%zu parity=exact\n",q.width,q.height,pattern,iteration,(long long)std::chrono::duration_cast<std::chrono::microseconds>(unpackedAt-start).count(),(long long)std::chrono::duration_cast<std::chrono::microseconds>(uploaded-unpackedAt).count(),(long long)std::chrono::duration_cast<std::chrono::microseconds>(rgbDone-uploaded).count(),(long long)std::chrono::duration_cast<std::chrono::microseconds>(rendered-rgbDone).count(),(long long)std::chrono::duration_cast<std::chrono::microseconds>(done-rendered).count(),actual.size());fflush(stdout);++checked;
   }
  }
  glDeleteFramebuffers(1,&fbo);glDeleteFramebuffers(1,&fboRgb);glDeleteTextures(4,textures);target.release(display);
 }
 printf("RAW10 GPU parity passed frames=%u\n",checked);
 glDeleteBuffers(1,&vbo);glDeleteProgram(program);glDeleteProgram(packProgram);glDeleteShader(packFs);glDeleteShader(vs);glDeleteShader(fs);eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(display,context);eglDestroySurface(display,surface);eglTerminate(display);
}
