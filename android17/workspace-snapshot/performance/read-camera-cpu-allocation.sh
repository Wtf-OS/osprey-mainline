#!/system/bin/sh
for name in android.hardware.camera.provider@2.4-service cameraserver com.android.camera2; do
 for pid in $(pidof "$name"); do
  echo "PROCESS $name $pid"
  grep -E 'Cpus_allowed_list|Mems_allowed_list' /proc/$pid/status
  cat /proc/$pid/cgroup
 done
done
for policy in /sys/devices/system/cpu/cpufreq/policy*; do
 echo "$policy"
 for value in scaling_governor scaling_cur_freq scaling_min_freq scaling_max_freq cpuinfo_max_freq; do
  echo "$value: $(cat "$policy/$value")"
 done
done
