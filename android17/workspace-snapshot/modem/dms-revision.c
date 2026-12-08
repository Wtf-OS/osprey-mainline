#include <libqrtr.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <unistd.h>

/* Read-only QMI DMS Get Revision (0x23); never changes radio or SIM state. */
static unsigned u16(const unsigned char *p) { return p[0] | ((unsigned)p[1] << 8); }
int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: dms-revision NODE PORT\n"); return 2; }
    char *end;
    unsigned long node = strtoul(argv[1], &end, 10);
    if (*end || node > UINT32_MAX) return 2;
    unsigned long port = strtoul(argv[2], &end, 10);
    if (*end || port > UINT32_MAX) return 2;
    int fd = qrtr_open(0);
    if (fd < 0) { perror("qrtr_open"); return 1; }
    const unsigned char req[] = {0, 1, 0, 0x23, 0, 0, 0};
    if (qrtr_sendto(fd, node, port, req, sizeof(req)) < 0) { perror("send"); return 1; }
    for (unsigned tries = 0; tries < 8; ++tries) {
        if (qrtr_poll(fd, 3000) <= 0) { fprintf(stderr,"DMS timeout\n"); return 1; }
        unsigned char buf[4096]; uint32_t from_node, from_port;
        int n = qrtr_recvfrom(fd, buf, sizeof(buf), &from_node, &from_port);
        if (n < 0) { perror("recv"); return 1; }
        if (from_node != node || from_port != port) continue;
        if (n < 7 || buf[0] != 2 || u16(buf+1) != 1 || u16(buf+3) != 0x23) continue;
        unsigned len = u16(buf+5);
        if (len != (unsigned)n-7) return 1;
        unsigned result = 0xffff, revision_len = 0;
        const unsigned char *revision = NULL;
        for (unsigned off=7; off < (unsigned)n;) {
            if ((unsigned)n-off < 3) return 1;
            unsigned type=buf[off], sz=u16(buf+off+1); off += 3;
            if (sz > (unsigned)n-off) return 1;
            if (type == 2 && sz == 4) { result=u16(buf+off); fprintf(stderr,"QMI result=%u error=%u\n", result,u16(buf+off+2)); }
            if (type == 1) { revision=buf+off; revision_len=sz; }
            off += sz;
        }
        if (result || !revision || !revision_len) return 1;
        printf("%.*s\n", (int)revision_len, revision);
        close(fd); return 0;
    }
    return 1;
}
