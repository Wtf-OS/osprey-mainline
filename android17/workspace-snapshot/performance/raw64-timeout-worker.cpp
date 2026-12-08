// Fault injection only: hold disposable frame descriptors until the HAL kills us.
#include "raw-abi-protocol.h"
#include <cassert>
#include <cstdlib>
#include <signal.h>

int main(int argc, char **argv)
{
    assert(argc == 2);
    const int socket = atoi(argv[1]);
    rawabi::Request request;
    std::array<int,2> fds;
    assert(rawabi::receiveRequest(socket,request,fds) == 1);
    raise(SIGSTOP);
    return 1;
}
