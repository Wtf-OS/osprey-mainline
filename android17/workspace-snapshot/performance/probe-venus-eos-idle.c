#include <errno.h>
#include <fcntl.h>
#include <linux/videodev2.h>
#include <linux/dma-heap.h>
#include <linux/dma-buf.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#define COUNT 4
#define FRAMES 30
#define WIDTH 1280
#define HEIGHT 720
struct mapped { unsigned char *data; unsigned length; int dmafd; };
static unsigned memory = V4L2_MEMORY_MMAP;
static int pixel_payload;

static void checked(int result, const char *operation) {
    if (result < 0) { perror(operation); exit(1); }
}
static void map_buffers(int fd, unsigned type, struct mapped *maps) {
    struct v4l2_requestbuffers req = {.count=COUNT, .type=type, .memory=memory};
    checked(ioctl(fd, VIDIOC_REQBUFS, &req), "REQBUFS");
    if (req.count < COUNT) { fprintf(stderr, "Insufficient buffers\n"); exit(1); }
    for (unsigned i=0; i<COUNT; i++) {
        struct v4l2_plane plane = {0};
        struct v4l2_buffer b = {.index=i, .type=type, .memory=memory,
                               .length=1, .m.planes=&plane};
        checked(ioctl(fd, VIDIOC_QUERYBUF, &b), "QUERYBUF");
        maps[i].length=plane.length;
        maps[i].dmafd=-1;
        int mapfd=fd;
        unsigned offset=plane.m.mem_offset;
        if (memory == V4L2_MEMORY_DMABUF) {
            int heap=open("/dev/dma_heap/system", O_RDWR|O_CLOEXEC);
            checked(heap, "open heap");
            struct dma_heap_allocation_data allocation = {.len=plane.length,
                .fd_flags=O_RDWR|O_CLOEXEC};
            checked(ioctl(heap, DMA_HEAP_IOCTL_ALLOC, &allocation), "allocate DMA");
            close(heap);
            mapfd=maps[i].dmafd=allocation.fd;
            offset=0;
        }
        maps[i].data=mmap(NULL, plane.length, PROT_READ|PROT_WRITE, MAP_SHARED, mapfd, offset);
        if (maps[i].data == MAP_FAILED) { perror("mmap"); exit(1); }
    }
}
static void sync_dma(struct mapped *map, unsigned long long flags) {
    if (map->dmafd < 0) return;
    struct dma_buf_sync sync = {.flags=flags};
    checked(ioctl(map->dmafd, DMA_BUF_IOCTL_SYNC, &sync), "DMA sync");
}
static void queue(int fd, unsigned type, unsigned index, struct mapped *maps,
                  unsigned used, unsigned frame) {
    struct v4l2_plane plane = {.length=maps[index].length, .bytesused=used};
    if (memory == V4L2_MEMORY_DMABUF) plane.m.fd=maps[index].dmafd;
    struct v4l2_buffer b = {.index=index, .type=type, .memory=memory,
                           .length=1, .m.planes=&plane};
    b.timestamp.tv_sec=frame/30;
    b.timestamp.tv_usec=(frame%30)*1000000/30;
    checked(ioctl(fd, VIDIOC_QBUF, &b), "QBUF");
}
int main(int argc, char **argv) {
    if (argc == 4 && (!strcmp(argv[3], "dmabuf") || !strcmp(argv[3], "dmabuf-pixels"))) {
        memory=V4L2_MEMORY_DMABUF;
        pixel_payload=!strcmp(argv[3], "dmabuf-pixels");
    } else if (argc != 3) { fprintf(stderr, "Usage: probe device output.h264 [dmabuf|dmabuf-pixels]\n"); return 1; }
    printf("memory=%s\n", memory == V4L2_MEMORY_DMABUF ? "DMABUF" : "MMAP");
    fflush(stdout);
    int fd=open(argv[1], O_RDWR|O_NONBLOCK);
    checked(fd, "open encoder");
    int out=open(argv[2], O_WRONLY|O_CREAT|O_TRUNC, 0600);
    checked(out, "open output");
    unsigned types[2]={V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE, V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE};
    struct v4l2_format formats[2];
    for (unsigned n=0; n<2; n++) {
        memset(&formats[n], 0, sizeof(formats[n]));
        formats[n].type=types[n];
        formats[n].fmt.pix_mp.width=WIDTH;
        formats[n].fmt.pix_mp.height=HEIGHT;
        formats[n].fmt.pix_mp.pixelformat=n ? V4L2_PIX_FMT_H264 : V4L2_PIX_FMT_NV12;
        formats[n].fmt.pix_mp.field=V4L2_FIELD_NONE;
        checked(ioctl(fd, VIDIOC_S_FMT, &formats[n]), "S_FMT");
        if (formats[n].fmt.pix_mp.num_planes != 1) { fprintf(stderr, "Unexpected plane layout\n"); return 1; }
        printf("type=%u %ux%u stride=%u size=%u\n", types[n], formats[n].fmt.pix_mp.width,
               formats[n].fmt.pix_mp.height, formats[n].fmt.pix_mp.plane_fmt[0].bytesperline,
               formats[n].fmt.pix_mp.plane_fmt[0].sizeimage);
    }
    struct mapped maps[2][COUNT];
    struct v4l2_control profile = {.id=V4L2_CID_MPEG_VIDEO_H264_PROFILE,
                                  .value=V4L2_MPEG_VIDEO_H264_PROFILE_BASELINE};
    checked(ioctl(fd, VIDIOC_S_CTRL, &profile), "H264 profile");
    struct v4l2_control level = {.id=V4L2_CID_MPEG_VIDEO_H264_LEVEL,
                                .value=V4L2_MPEG_VIDEO_H264_LEVEL_4_0};
    checked(ioctl(fd, VIDIOC_S_CTRL, &level), "H264 level");
    struct v4l2_selection selection = {.type=V4L2_BUF_TYPE_VIDEO_OUTPUT,
                                       .target=V4L2_SEL_TGT_CROP,
                                       .r={.width=WIDTH, .height=HEIGHT}};
    checked(ioctl(fd, VIDIOC_S_SELECTION, &selection), "visible crop");
    struct v4l2_streamparm parm = {.type=V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE};
    parm.parm.output.timeperframe.numerator=1;
    parm.parm.output.timeperframe.denominator=30;
    checked(ioctl(fd, VIDIOC_S_PARM, &parm), "frame rate");
    for (unsigned n=0; n<2; n++) map_buffers(fd, types[n], maps[n]);
    unsigned stride=formats[0].fmt.pix_mp.plane_fmt[0].bytesperline;
    unsigned used=formats[0].fmt.pix_mp.plane_fmt[0].sizeimage;
    if (pixel_payload) used=stride*formats[0].fmt.pix_mp.height*3/2;
    printf("input payload=%u, allocation=%u\n", used, maps[0][0].length);
    fflush(stdout);
    for (unsigned i=0; i<COUNT; i++) {
        if (stride < WIDTH || maps[0][i].length < used || used < stride*HEIGHT) return 1;
        sync_dma(&maps[0][i], DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE);
        memset(maps[0][i].data, 128, maps[0][i].length);
        for (unsigned y=0; y<HEIGHT; y++)
            memset(maps[0][i].data + y*stride, 32+i*48, WIDTH);
        sync_dma(&maps[0][i], DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE);
        queue(fd, types[1], i, maps[1], 0, 0);
        queue(fd, types[0], i, maps[0], used, i);
    }
    checked(ioctl(fd, VIDIOC_STREAMON, &types[1]), "STREAMON capture");
    checked(ioctl(fd, VIDIOC_STREAMON, &types[0]), "STREAMON output");
    unsigned submitted=COUNT, received=0;
    struct timespec started, now;
    clock_gettime(CLOCK_MONOTONIC, &started);
    while (received < FRAMES) {
        clock_gettime(CLOCK_MONOTONIC, &now);
        if (now.tv_sec - started.tv_sec >= 20) { fprintf(stderr, "Encoding deadline exceeded\n"); return 1; }
        struct pollfd p = {.fd=fd, .events=POLLIN|POLLOUT};
        int ready=poll(&p, 1, 5000);
        checked(ready, "poll");
        if (!ready) { fprintf(stderr, "Encoding timeout at frame %u\n", received); return 1; }
        for (unsigned n=0; n<2; n++) {
            struct v4l2_plane plane = {0};
            struct v4l2_buffer b = {.type=types[n], .memory=memory,
                                   .length=1, .m.planes=&plane};
            if (ioctl(fd, VIDIOC_DQBUF, &b)) {
                if (errno == EAGAIN) continue;
                perror("DQBUF"); return 1;
            }
            if (b.index >= COUNT || (b.flags & V4L2_BUF_FLAG_ERROR)) {
                fprintf(stderr, "Invalid/error buffer\n"); return 1;
            }
            if (n) {
                if (plane.bytesused > maps[n][b.index].length || plane.data_offset > plane.bytesused) return 1;
                unsigned length=plane.bytesused-plane.data_offset;
                sync_dma(&maps[n][b.index], DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ);
                ssize_t written=write(out, maps[n][b.index].data+plane.data_offset, length);
                sync_dma(&maps[n][b.index], DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ);
                checked((int)written, "write");
                if ((unsigned)written != length) { fprintf(stderr, "Short output write\n"); return 1; }
                received++;
                queue(fd, types[n], b.index, maps[n], 0, 0);
            } else if (submitted < FRAMES) {
                queue(fd, types[n], b.index, maps[n], used, submitted++);
            }
        }
    }
    printf("Waiting 5 seconds without input before STREAMOFF\n");
    fflush(stdout);
    sleep(5);
    FILE *status=fopen("/sys/devices/platform/soc@0/1d00000.video-codec/1d00000.video-codec:video-encoder/power/runtime_status", "r");
    if (!status) { perror("runtime status"); return 1; }
    char state[32]={0};
    if (!fgets(state,sizeof(state),status)) return 1;
    fclose(status);
    printf("Encoder before STREAMOFF: %s",state);
    fflush(stdout);
    if (strcmp(state,"suspended\n")) { fprintf(stderr,"Idle suspend not exercised\n"); return 1; }
    struct v4l2_encoder_cmd drain={.cmd=V4L2_ENC_CMD_STOP};
    checked(ioctl(fd,VIDIOC_ENCODER_CMD,&drain),"ENCODER_CMD STOP after idle");
    printf("EOS command accepted after idle\n");
    fflush(stdout);
    for (unsigned n=0; n<2; n++) {
        checked(ioctl(fd, VIDIOC_STREAMOFF, &types[n]), "STREAMOFF");
        for (unsigned i=0; i<COUNT; i++) {
            munmap(maps[n][i].data, maps[n][i].length);
            if (maps[n][i].dmafd >= 0) close(maps[n][i].dmafd);
        }
    }
    close(out); close(fd);
    printf("Encoded %u frames\n", received);
    return 0;
}
