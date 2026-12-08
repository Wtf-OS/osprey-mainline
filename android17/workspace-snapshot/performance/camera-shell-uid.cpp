#include <unistd.h>
#include <grp.h>
#include <cstdio>
int main(int argc, char **argv) {
    if (argc < 2 || getuid() != 0) return 2;
    if (setgroups(0, nullptr) || setgid(2000) || setuid(2000)) { perror("drop to shell"); return 1; }
    execvp(argv[1], argv + 1);
    perror("exec shell command");
    return 1;
}
