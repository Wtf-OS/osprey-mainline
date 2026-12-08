#include <hardware/gralloc.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <sys/wait.h>
#include <unistd.h>
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

constexpr size_t payload = 4 * 1024 * 1024;
static gralloc_module_t *openModule(const char *path, alloc_device_t **device) {
    void *library = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!library) fprintf(stderr, "%s\n", dlerror());
    assert(library);
    auto *module = static_cast<gralloc_module_t *>(dlsym(library, HAL_MODULE_INFO_SYM_AS_STR));
    assert(module && gralloc_open(&module->common, device) == 0);
    return module;
}

int main(int argc, char **argv) {
    assert(argc == 2 || (argc == 4 && !strcmp(argv[1], "--import")));
    bool importer = argc == 4;
    alloc_device_t *device = nullptr;
    auto *module = openModule(argv[importer ? 2 : 1], &device);
    if (importer) {
        int fd = std::stoi(argv[3]);
        size_t size;
        assert(read(fd, &size, sizeof(size)) == sizeof(size));
        alignas(8) char storage[1024];
        assert(size >= sizeof(native_handle_t) && size <= sizeof(storage));
        assert(read(fd, storage, size) == static_cast<ssize_t>(size));
        auto *handle = reinterpret_cast<native_handle_t *>(storage);
        assert(handle->numFds > 0 && handle->numInts > 0);
        assert(size == sizeof(native_handle_t) + sizeof(int) * (handle->numFds + handle->numInts));
        assert(module->registerBuffer(module, handle) == 0);
        void *address = nullptr;
        assert(module->lock(module, handle, GRALLOC_USAGE_SW_READ_OFTEN, 0, 0,
                            payload, 1, &address) == 0);
        std::vector<unsigned char> actual(payload);
        std::vector<long long> times;
        for (int i = 0; i < 8; ++i) {
            auto start = std::chrono::steady_clock::now();
            memcpy(actual.data(), address, payload);
            times.push_back(std::chrono::duration_cast<std::chrono::microseconds>(
                                std::chrono::steady_clock::now() - start).count());
            for (size_t j = 0; j < payload; ++j) assert(actual[j] == ((j * 37 + (j >> 10)) & 255));
        }
        printf("import_first_us=%lld ", times.front());
        std::sort(times.begin(), times.end());
        printf("import_median_us=%lld parity=exact\n", times[times.size() / 2]);
        assert(module->unlock(module, handle) == 0);
        assert(module->unregisterBuffer(module, handle) == 0);
        assert(gralloc_close(device) == 0);
        return 0;
    }
    for (int usage : {0x33, 0x20033}) {
        buffer_handle_t handle = nullptr;
        int stride;
        assert(device->alloc(device, payload, 1, HAL_PIXEL_FORMAT_BLOB, usage, &handle, &stride) == 0);
        void *address = nullptr;
        assert(module->lock(module, handle, GRALLOC_USAGE_SW_WRITE_OFTEN, 0, 0, payload, 1, &address) == 0);
        for (size_t j = 0; j < payload; ++j) static_cast<unsigned char *>(address)[j] = (j * 37 + (j >> 10)) & 255;
        assert(module->unlock(module, handle) == 0);
        int pipefd[2];
        assert(pipe(pipefd) == 0);
        size_t size = sizeof(native_handle_t) + sizeof(int) * (handle->numFds + handle->numInts);
        assert(write(pipefd[1], &size, sizeof(size)) == sizeof(size));
        assert(write(pipefd[1], handle, size) == static_cast<ssize_t>(size));
        printf("usage=0x%x ", usage);
        fflush(stdout);
        pid_t child = fork();
        assert(child >= 0);
        if (!child) {
            for (int j = 0; j < handle->numFds; ++j) assert(fcntl(handle->data[j], F_SETFD, 0) == 0);
            execl("/proc/self/exe", argv[0], "--import", argv[1], std::to_string(pipefd[0]).c_str(), nullptr);
            _exit(127);
        }
        close(pipefd[0]); close(pipefd[1]);
        int status;
        assert(waitpid(child, &status, 0) == child && WIFEXITED(status) && WEXITSTATUS(status) == 0);
        assert(device->free(device, handle) == 0);
    }
    assert(gralloc_close(device) == 0);
}
