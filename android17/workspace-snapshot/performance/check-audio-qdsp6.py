"""Run the production mixer/PCM paths with native and QDSP6 controls."""
from pathlib import Path
import subprocess
import tempfile

source = Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common/audio/mainline/audio_hw.c').read_text()
speaker = source[source.index('static int setup_speaker('):source.index('static uint32_t out_get_sample_rate(')]
capture = source[source.index('static ssize_t in_read('):source.index('static int in_get_capture_position(')]
fixtures = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdatomic.h>
#include <string.h>
#include <sys/types.h>
#include <errno.h>
#define ALOGE(...) ((void)0)
#define PCM_FORMAT_S16_LE 0
#define PCM_IN 1
#define PCM_MONOTONIC 2
struct mixer { int dummy; } mixer;
struct mixer_ctl { int dummy; } regular, dsp;
struct pcm { int dummy; } pcm;
struct pcm_config { unsigned channels, rate, period_size, period_count, format; } opened;
struct audio_stream_in { int dummy; };
struct stub_audio_device { atomic_bool mic_muted; } device;
struct stub_stream_in {
    struct audio_stream_in stream;
    struct pcm *pcm;
    int lock;
    struct stub_audio_device *device;
    bool back_mic;
    int64_t frames_read;
};
static bool qdsp6, fail_dsp, fail_open, fail_read, fail_mixer;
static int opens, closes, dsp_writes;
static struct mixer *mixer_open(int n) { return fail_mixer ? NULL : &mixer; }
static struct mixer_ctl *mixer_get_ctl_by_name(struct mixer *m, const char *name) {
    if (strstr(name, "MultiMedia")) return qdsp6 ? &dsp : NULL;
    return &regular;
}
static int mixer_ctl_set_value(struct mixer_ctl *c, int n, int v) {
    if (c == &dsp) { ++dsp_writes; assert(v == 1); return fail_dsp ? -1 : 0; }
    return 0;
}
static int mixer_ctl_set_enum_by_string(struct mixer_ctl *c, const char *s) { return 0; }
static void mixer_close(struct mixer *m) {}
static void pthread_mutex_lock(int *m) {}
static void pthread_mutex_unlock(int *m) {}
static struct pcm *pcm_open(int card, int dev, int flags, struct pcm_config *c) {
    assert(card == 0 && dev == 1 && flags == (PCM_IN | PCM_MONOTONIC));
    ++opens; opened = *c; return fail_open ? NULL : &pcm;
}
static int pcm_is_ready(struct pcm *p) { return 1; }
static const char *pcm_get_error(struct pcm *p) { return "test"; }
static void pcm_close(struct pcm *p) { ++closes; }
static int pcm_read(struct pcm *p, void *b, size_t n) { memset(b, 1, n); return fail_read ? -1 : 0; }
static size_t audio_stream_in_frame_size(struct audio_stream_in *s) { return 4; }
static void usleep(int64_t n) {}
'''
checks = r'''
int main(void) {
    unsigned char data[16];
    for (int backend = 0; backend < 2; ++backend) {
        qdsp6 = backend; dsp_writes = opens = closes = 0;
        assert(setup_speaker() == 0);
        assert(dsp_writes == backend);
        struct stub_stream_in in = { .device = &device };
        assert(in_read(&in.stream, data, sizeof(data)) == sizeof(data));
        assert(opens == 1 && opened.channels == 2 && opened.rate == 48000);
        assert(opened.period_size == (backend ? 960 : 6144));
        assert(opened.period_count == (backend ? 4 : 2));
        assert(dsp_writes == 2 * backend && in.frames_read == 4 && data[0] == 1);
        atomic_store(&device.mic_muted, true);
        assert(in_read(&in.stream, data, sizeof(data)) == sizeof(data));
        for (unsigned i = 0; i < sizeof(data); ++i) assert(data[i] == 0);
        atomic_store(&device.mic_muted, false);
        fail_read = true;
        assert(in_read(&in.stream, data, sizeof(data)) == -EIO);
        assert(!in.pcm && closes == 1);
        fail_read = false; fail_open = true;
        assert(in_read(&in.stream, data, sizeof(data)) == -ENODEV && !in.pcm);
        fail_open = false;
    }
    qdsp6 = true; fail_dsp = true; opens = 0;
    assert(setup_speaker() == -ENODEV);
    struct stub_stream_in in = { .device = &device };
    assert(in_read(&in.stream, data, sizeof(data)) == -ENODEV && opens == 0);
    fail_dsp = false; fail_mixer = true;
    assert(setup_speaker() == -ENODEV);
    assert(in_read(&in.stream, data, sizeof(data)) == -ENODEV && opens == 0);
}
'''
with tempfile.TemporaryDirectory() as directory:
    c = Path(directory) / 'audio-check.c'
    binary = Path(directory) / 'audio-check'
    c.write_text(fixtures + speaker + capture + checks)
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wno-unused-function', '-Wno-unused-parameter', str(c), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
print('Production audio checks passed: native/QDSP6 routing, PCM periods, mute and errors')
