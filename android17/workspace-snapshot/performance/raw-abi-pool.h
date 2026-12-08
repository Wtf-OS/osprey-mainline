/* SPDX-License-Identifier: LGPL-2.1-or-later */
#pragma once
#include <array>
#include <cassert>
#include <cstdint>
#include <pthread.h>

namespace rawabi {
// Single caller; run() joins all work before request mappings can be released.
class Pool {
public:
    Pool()
    {
        for (unsigned i = 0; i < workers_.size(); ++i) {
            tokens_[i] = {this, i};
            started_[i] = !pthread_create(&workers_[i], nullptr, entry, &tokens_[i]);
        }
    }
    Pool(const Pool &) = delete;
    Pool &operator=(const Pool &) = delete;
    ~Pool()
    {
        pthread_mutex_lock(&mutex_);
        stopping_ = true;
        pthread_cond_broadcast(&ready_);
        pthread_mutex_unlock(&mutex_);
        for (unsigned i = 0; i < workers_.size(); ++i)
            if (started_[i]) pthread_join(workers_[i], nullptr);
        pthread_cond_destroy(&done_);
        pthread_cond_destroy(&ready_);
        pthread_mutex_destroy(&mutex_);
    }

    void run(void *(*function)(void *), const std::array<void *, 4> &arguments)
    {
        pthread_mutex_lock(&mutex_);
        assert(!pending_ && !stopping_);
        function_ = function;
        arguments_ = arguments;
        for (bool started : started_) pending_ += started;
        ++generation_;
        pthread_cond_broadcast(&ready_);
        pthread_mutex_unlock(&mutex_);
        for (unsigned i = 0; i < workers_.size(); ++i)
            if (!started_[i]) function(arguments[i]);
        function(arguments[3]);
        pthread_mutex_lock(&mutex_);
        while (pending_) pthread_cond_wait(&done_, &mutex_);
        function_ = nullptr;
        arguments_.fill(nullptr);
        pthread_mutex_unlock(&mutex_);
    }

private:
    struct Token { Pool *pool; unsigned index; };
    static void *entry(void *opaque)
    {
        auto &token = *static_cast<Token *>(opaque);
        Pool &pool = *token.pool;
        uint64_t observed = 0;
        pthread_mutex_lock(&pool.mutex_);
        for (;;) {
            while (!pool.stopping_ && observed == pool.generation_)
                pthread_cond_wait(&pool.ready_, &pool.mutex_);
            if (pool.stopping_) break;
            observed = pool.generation_;
            auto function = pool.function_;
            void *argument = pool.arguments_[token.index];
            pthread_mutex_unlock(&pool.mutex_);
            function(argument);
            pthread_mutex_lock(&pool.mutex_);
            assert(pool.pending_);
            if (!--pool.pending_) pthread_cond_signal(&pool.done_);
        }
        pthread_mutex_unlock(&pool.mutex_);
        return nullptr;
    }

    pthread_mutex_t mutex_ = PTHREAD_MUTEX_INITIALIZER;
    pthread_cond_t ready_ = PTHREAD_COND_INITIALIZER, done_ = PTHREAD_COND_INITIALIZER;
    std::array<pthread_t, 3> workers_{};
    std::array<Token, 3> tokens_{};
    std::array<bool, 3> started_{};
    std::array<void *, 4> arguments_{};
    void *(*function_)(void *) = nullptr;
    uint64_t generation_ = 0;
    unsigned pending_ = 0;
    bool stopping_ = false;
};
}
