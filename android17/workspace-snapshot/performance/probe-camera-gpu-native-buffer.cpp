// Offscreen transfer floor only: no sensor, display-plane or ISP changes.
#include <EGL/egl.h>
#include <GLES2/gl2.h>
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

int main()
{
    EGLDisplay display = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    EGLint major, minor;
    assert(display != EGL_NO_DISPLAY && eglInitialize(display, &major, &minor));
    const EGLint attributes[]{EGL_SURFACE_TYPE, EGL_PBUFFER_BIT,
        EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_RED_SIZE, 8,
        EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_NONE};
    EGLConfig config;
    EGLint count;
    assert(eglChooseConfig(display, attributes, &config, 1, &count) && count);
    const EGLint surfaceAttributes[]{EGL_WIDTH, 1, EGL_HEIGHT, 1, EGL_NONE};
    const EGLint contextAttributes[]{EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE};
    EGLSurface surface = eglCreatePbufferSurface(display, config, surfaceAttributes);
    EGLContext context = eglCreateContext(display, config, EGL_NO_CONTEXT, contextAttributes);
    assert(surface != EGL_NO_SURFACE && context != EGL_NO_CONTEXT);
    assert(eglMakeCurrent(display, surface, surface, context));
    std::printf("renderer=%s version=%s\n", glGetString(GL_RENDERER), glGetString(GL_VERSION));

    const char *vertex = "attribute vec2 position; varying vec2 uv; void main(){"
        "uv=position*0.5+0.5; gl_Position=vec4(position,0.0,1.0);}";
    const char *fragment = "precision highp float; uniform sampler2D raw;"
        "void main(){vec2 xy=floor(gl_FragCoord.xy);float v=texture2D(raw,(xy+0.5)/vec2(2424.0,1080.0)).r;"
        "gl_FragColor=vec4(v,1.0-v,step(0.5,v),1.0);}";
    GLuint vs = shader(GL_VERTEX_SHADER, vertex), fs = shader(GL_FRAGMENT_SHADER, fragment);
    GLuint program = glCreateProgram();
    glAttachShader(program, vs); glAttachShader(program, fs);
    glBindAttribLocation(program, 0, "position"); glLinkProgram(program);
    GLint linked = 0; glGetProgramiv(program, GL_LINK_STATUS, &linked); assert(linked);
    glUseProgram(program); glUniform1i(glGetUniformLocation(program, "raw"), 0);
    const GLfloat vertices[]{-1,-1, 1,-1, -1,1, 1,1};
    GLuint vbo; glGenBuffers(1, &vbo); glBindBuffer(GL_ARRAY_BUFFER, vbo);
    glBufferData(GL_ARRAY_BUFFER, sizeof(vertices), vertices, GL_STATIC_DRAW);
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, nullptr); glEnableVertexAttribArray(0);
    GLuint textures[2]; glGenTextures(2, textures);
    for (auto texture : textures) {
        glBindTexture(GL_TEXTURE_2D, texture);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    }
    std::vector<unsigned char> raw(2424 * 1080);
    for (size_t i = 0; i < raw.size(); ++i) raw[i] = (i * 37) & 255;
    glBindTexture(GL_TEXTURE_2D, textures[0]);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_LUMINANCE, 2424, 1080, 0, GL_LUMINANCE,
                 GL_UNSIGNED_BYTE, raw.data());
    GLuint fbo; glGenFramebuffers(1, &fbo); glBindFramebuffer(GL_FRAMEBUFFER, fbo);
    using Clock = std::chrono::steady_clock;
    NativeTarget nativeTarget;
    for (unsigned mode = 1; mode < 3; ++mode) {
        const unsigned width = mode ? 480 : 1920, height = mode ? 1620 : 1080;
        std::vector<unsigned char> pixels(width * height * 4);
        glBindTexture(GL_TEXTURE_2D, textures[1]);
        if(mode==2) nativeTarget.init(display,width,height);
        else glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr);
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, textures[1], 0);
        assert(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE);
        glBindTexture(GL_TEXTURE_2D, textures[0]); glViewport(0, 0, width, height);
        glFinish();
        for (unsigned iteration = 0; iteration < 20; ++iteration) {
            auto start = Clock::now();
            glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 2424, 1080, GL_LUMINANCE,
                            GL_UNSIGNED_BYTE, raw.data());
            glFinish(); auto uploaded = Clock::now();
            glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
            if(mode==2){glFinish();nativeTarget.copy(pixels.data());}
            else glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE, pixels.data());
            glFinish(); auto finished = Clock::now();
            assert(glGetError() == GL_NO_ERROR && pixels[3] == 255);
            std::printf("mode=%u iteration=%u upload_us=%lld draw_read_us=%lld bytes=%zu\n",
                mode, iteration,
                static_cast<long long>(std::chrono::duration_cast<std::chrono::microseconds>(uploaded-start).count()),
                static_cast<long long>(std::chrono::duration_cast<std::chrono::microseconds>(finished-uploaded).count()), pixels.size());
            std::fflush(stdout);
        }
        if(mode==2) {
            for(unsigned y=0;y<height;++y) for(unsigned x=0;x<width;++x) {
                const auto value=raw[size_t(std::min(y,1079U))*2424+x];
                const size_t offset=(size_t(y)*width+x)*4;
                assert(pixels[offset]==value && pixels[offset+1]==255-value &&
                       pixels[offset+2]==(value>=128?255:0) && pixels[offset+3]==255);
            }
            std::printf("native_pixel_parity=passed bytes=%zu\n",pixels.size());
        }
    }
    glDeleteFramebuffers(1, &fbo); glDeleteTextures(2, textures); glDeleteBuffers(1, &vbo);
    glDeleteProgram(program); glDeleteShader(vs); glDeleteShader(fs);
    nativeTarget.release(display);
    eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
    eglDestroyContext(display, context); eglDestroySurface(display, surface); eglTerminate(display);
}
