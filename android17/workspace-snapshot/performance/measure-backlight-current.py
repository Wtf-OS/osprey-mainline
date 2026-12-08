"""Compare the missing LED power gate at otherwise unchanged screen-off state."""
from pathlib import Path
import json
import statistics
import subprocess
import time

adb = [r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe', '-s', 'ZY2223C9DZ']
def shell(command):
    return subprocess.check_output(adb + ['shell', command], text=True, timeout=15).strip()

assert shell('id -u') == '0'
assert shell('cat /sys/class/backlight/osprey-backlight/bl_power') == '4'
assert shell('i2cget -y 0 0x64 0x0e') == '0x01'
result = {}
try:
    for state in (1, 0):
        shell('i2cset -y 0 0x64 0x0e ' + str(state) + ' b')
        samples = []
        time.sleep(3)
        for _ in range(7):
            assert shell('cat /sys/class/backlight/osprey-backlight/bl_power') == '4', 'Display woke: discard comparison'
            lines = shell('cat /sys/class/power_supply/*/current_now').splitlines()
            assert len(lines) == 1, lines
            samples.append(int(lines[0]))
            time.sleep(2)
        result[str(state)] = dict(samples_uA=samples, median_uA=statistics.median(samples))
finally:
    shell('i2cset -y 0 0x64 0x0e 1 b')
result['note'] = 'USB charging held constant; positive current is battery charging. Compare short-term medians, not standby drain.'
(Path(__file__).resolve().parent / 'backlight-current.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
