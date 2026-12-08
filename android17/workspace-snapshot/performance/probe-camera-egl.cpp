// Offscreen capability probe only; does not open camera or display planes.
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <cstdio>

int main()
{
    for (unsigned attempt = 0; attempt < 2; ++attempt) {
        EGLDisplay display = attempt == 0 ?
            eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, nullptr) :
            eglGetDisplay(EGL_DEFAULT_DISPLAY);
        EGLint major = 0, minor = 0;
        const bool initialized = display != EGL_NO_DISPLAY && eglInitialize(display, &major, &minor);
        std::printf("platform=%s initialized=%d error=0x%x\n", attempt ? "default" : "surfaceless", initialized, eglGetError());
        if (!initialized) continue;
        const EGLint attributes[]{EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,
                                  EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};
        EGLConfig config{}; EGLint count = 0;
        if (!eglChooseConfig(display, attributes, &config, 1, &count) || !count) { eglTerminate(display); continue; }
        const EGLint size[]{EGL_WIDTH,1,EGL_HEIGHT,1,EGL_NONE};
        const EGLint version[]{EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
        EGLSurface surface = eglCreatePbufferSurface(display, config, size);
        EGLContext context = eglCreateContext(display, config, EGL_NO_CONTEXT, version);
        if (surface != EGL_NO_SURFACE && context != EGL_NO_CONTEXT && eglMakeCurrent(display, surface, surface, context)) {
            std::printf("EGL=%d.%d vendor=%s\nGL=%s\nRenderer=%s\n", major, minor,
                        eglQueryString(display,EGL_VENDOR), glGetString(GL_VERSION), glGetString(GL_RENDERER));
            std::printf("EGL extensions=%s\n", eglQueryString(display,EGL_EXTENSIONS));
            eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
        } else {
            std::printf("context failed error=0x%x\n", eglGetError());
        }
        if (context != EGL_NO_CONTEXT) eglDestroyContext(display, context);
        if (surface != EGL_NO_SURFACE) eglDestroySurface(display, surface);
        eglTerminate(display);
    }
}
