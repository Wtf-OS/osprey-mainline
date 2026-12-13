#!/system/bin/sh
am force-stop com.android.calculator2
input keyevent KEYCODE_HOME
sleep 2
atrace --async_start -b 2048 gfx view wm am dalvik sched freq disk memreclaim binder_driver
simpleperf record -a -e cpu-clock -f 99 --duration 10 -o /data/local/tmp/calculator-perf.data > /data/local/tmp/calculator-perf-status.txt 2>&1 &
profiler_pid=$!
am start -W -n com.android.calculator2/.Calculator > /data/local/tmp/calculator-start.txt
wait "$profiler_pid"
atrace --async_stop > /data/local/tmp/calculator-atrace.txt
simpleperf report -i /data/local/tmp/calculator-perf.data --sort comm,pid,symbol > /data/local/tmp/calculator-perf-report.txt 2>&1
cat /data/local/tmp/calculator-start.txt
cat /data/local/tmp/calculator-perf-status.txt
