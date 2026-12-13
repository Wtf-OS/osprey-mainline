#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <linux/netlink.h>
#include <netinet/in.h>

int main(void) {
    int nl = socket(AF_NETLINK, SOCK_RAW, 5);
    assert(nl >= 0);
    struct sockaddr_nl local = {.nl_family=AF_NETLINK, .nl_pid=getpid(), .nl_groups=1};
    assert(bind(nl, (struct sockaddr *)&local, sizeof(local)) == 0);
    struct timeval timeout = {.tv_sec=5};
    assert(setsockopt(nl, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout)) == 0);
    int udp = socket(AF_INET, SOCK_DGRAM, 0);
    assert(udp >= 0);
    struct sockaddr_in dst = {.sin_family=AF_INET, .sin_port=htons(51337), .sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
    char payload[256] = {0};
    assert(sendto(udp, payload, sizeof(payload), 0, (struct sockaddr *)&dst, sizeof(dst)) == sizeof(payload));
    char buf[4096];
    int found = 0;
    for (int i=0; i<16 && !found; ++i) {
        ssize_t n = recv(nl, buf, sizeof(buf), 0);
        if (n < 0) { perror("quota alert recv"); break; }
        struct nlmsghdr *msg = (struct nlmsghdr *)buf;
        /* The running ARM64 kernel emits the 64-bit ULOG layout (prefix offset 72). */
        if (n >= NLMSG_HDRLEN+72+32 && msg->nlmsg_type == 112 &&
            memcmp(buf+NLMSG_HDRLEN+72, "codexProbe", sizeof("codexProbe")) == 0) found=1;
    }
    close(udp); close(nl);
    assert(found);
    puts("QUOTA_NETLINK_ALERT_OK");
    return 0;
}
