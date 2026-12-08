// Offscreen transfer floor only: no sensor, display-plane or ISP changes.
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <vector>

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
    const char *fragment = "precision mediump float; varying vec2 uv; uniform sampler2D raw;"
        "void main(){gl_FragColor=vec4(texture2D(raw,uv).rrr,1.0);}";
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
    for (unsigned mode = 0; mode < 2; ++mode) {
        const unsigned width = mode ? 480 : 1920, height = mode ? 1620 : 1080;
        std::vector<unsigned char> pixels(width * height * 4);
        glBindTexture(GL_TEXTURE_2D, textures[1]);
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr);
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
            glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE, pixels.data());
            glFinish(); auto finished = Clock::now();
            assert(glGetError() == GL_NO_ERROR && pixels[3] == 255);
            std::printf("mode=%u iteration=%u upload_us=%lld draw_read_us=%lld bytes=%zu\n",
                mode, iteration,
                static_cast<long long>(std::chrono::duration_cast<std::chrono::microseconds>(uploaded-start).count()),
                static_cast<long long>(std::chrono::duration_cast<std::chrono::microseconds>(finished-uploaded).count()), pixels.size());
            std::fflush(stdout);
        }
    }
    glDeleteFramebuffers(1, &fbo); glDeleteTextures(2, textures); glDeleteBuffers(1, &vbo);
    glDeleteProgram(program); glDeleteShader(vs); glDeleteShader(fs);
    eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
    eglDestroyContext(display, context); eglDestroySurface(display, surface); eglTerminate(display);
}
