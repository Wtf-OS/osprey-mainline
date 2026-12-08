/* SPDX-License-Identifier: LGPL-2.1-or-later */
#include <pthread.h>
#include <cerrno>
#include <unistd.h>

static unsigned allowedCreates, attemptedCreates;
static int testThreadCreate(pthread_t *thread, const pthread_attr_t *attributes,
                            void *(*function)(void *), void *argument)
{
    if (attemptedCreates++ >= allowedCreates) return EAGAIN;
    return pthread_create(thread, attributes, function, argument);
}
#define pthread_create testThreadCreate
#include "raw-abi-pool.h"
#undef pthread_create

struct Job { unsigned expected, *output; };
static void *runJob(void *argument)
{
    auto &job = *static_cast<Job *>(argument);
    if (job.expected % 3 == 0) usleep(100);
    *job.output = job.expected;
    return nullptr;
}

int main()
{
    for (unsigned allowed = 0; allowed <= 3; ++allowed) {
        allowedCreates = allowed; attemptedCreates = 0;
        rawabi::Pool pool;
        assert(attemptedCreates == 3);
        for (unsigned generation = 1; generation <= 200; ++generation) {
            std::array<unsigned, 4> output{};
            std::array<Job, 4> jobs;
            std::array<void *, 4> arguments;
            for (unsigned i = 0; i < 4; ++i) {
                jobs[i] = {generation * 4 + i, &output[i]};
                arguments[i] = &jobs[i];
            }
            pool.run(runJob, arguments);
            for (unsigned i = 0; i < 4; ++i) assert(output[i] == generation * 4 + i);
        }
        assert(attemptedCreates == 3);
    }
}
