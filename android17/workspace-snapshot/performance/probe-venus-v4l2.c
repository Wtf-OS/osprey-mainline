#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/videodev2.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(int argc, char **argv) {
    assert(argc == 2);
    int fd = open(argv[1], O_RDWR | O_NONBLOCK);
    if (fd < 0) { perror("open"); return 1; }
    struct v4l2_capability cap = {0};
    if (ioctl(fd, VIDIOC_QUERYCAP, &cap)) { perror("QUERYCAP"); close(fd); return 1; }
    printf("driver=%s card=%s capabilities=%08x device_caps=%08x\n",
           cap.driver, cap.card, cap.capabilities, cap.device_caps);
    int h264 = 0, nv12 = 0;
    for (unsigned type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
         type <= V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE; type++) {
        struct v4l2_fmtdesc fmt = {.type = type};
        for (fmt.index = 0; ioctl(fd, VIDIOC_ENUM_FMT, &fmt) == 0; fmt.index++) {
            printf("type=%u format=%.4s description=%s\n", type, (char *)&fmt.pixelformat, fmt.description);
            h264 |= type == V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE && fmt.pixelformat == V4L2_PIX_FMT_H264;
            nv12 |= type == V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE && fmt.pixelformat == V4L2_PIX_FMT_NV12;
        }
        if (errno != EINVAL) { perror("ENUM_FMT"); close(fd); return 1; }
    }
    close(fd);
    assert(h264 && nv12);
    return 0;
}
