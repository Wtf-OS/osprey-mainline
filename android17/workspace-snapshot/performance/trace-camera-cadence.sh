#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
trace=/sys/kernel/tracing/instances/osprey_camera_cadence
[ ! -d "$trace" ]
mkdir "$trace"
trap 'echo 0 > "$trace/tracing_on"; rmdir "$trace"' EXIT
echo 256 > "$trace/buffer_size_kb"
echo mono > "$trace/trace_clock"
echo 'irq == 71' > "$trace/events/irq/irq_handler_entry/filter"
echo 'minor == 0' > "$trace/events/v4l2/v4l2_qbuf/filter"
echo 'minor == 0' > "$trace/events/v4l2/v4l2_dqbuf/filter"
echo 1 > "$trace/events/irq/irq_handler_entry/enable"
echo 1 > "$trace/events/v4l2/v4l2_qbuf/enable"
echo 1 > "$trace/events/v4l2/v4l2_dqbuf/enable"
echo 1 > "$trace/events/vb2/vb2_buf_done/enable"
echo 1 > "$trace/tracing_on"
sleep 10
echo 0 > "$trace/tracing_on"
cat "$trace/trace" > /data/local/tmp/camera-cadence.trace
