"""Print long slices and blocked time of one thread: python slices.py TRACE TID FROM TO [min_ms]."""
import re, sys
path, tid, lo, hi = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
minimum = float(sys.argv[5]) / 1000 if len(sys.argv) > 5 else 0.02
LINE = re.compile(r'^\s*(.+?)-(\d+)\s+\(\s*[\d-]+\)\s+\[\d+\]\s+\S+\s+([\d.]+): (\w+): (.*)')
stack = []; state = {}; blocked = {}; runnable = 0.0; last_sleep = None; last_wake = None
for line in open(path, errors='replace'):
    m = LINE.match(line)
    if not m:
        continue
    t = float(m.group(3)); ev = m.group(4); body = m.group(5)
    if t > hi + 2:
        break
    if ev == 'tracing_mark_write' and m.group(2) == tid:
        if body.startswith('B|'):
            stack.append((body.split('|', 2)[2] if body.count('|') >= 2 else '', t))
        elif body.startswith('E|') and stack:
            name, b = stack.pop()
            if b >= lo and b <= hi and t - b >= minimum:
                print(f'{b:.3f} {1000*(t-b):7.1f} ms {"  "*len(stack)}{name[:110]}')
    elif ev == 'sched_switch' and lo <= t <= hi:
        if f'prev_pid={tid} ' in body:
            st = re.search(r'prev_state=(\S+)', body).group(1)
            last_sleep = (t, st)
        elif f'next_pid={tid} ' in body and last_sleep:
            st = last_sleep[1]
            start = last_wake if (last_wake and last_wake > last_sleep[0]) else None
            blocked[st] = blocked.get(st, 0) + (t - last_sleep[0])
            last_sleep = None
    elif ev == 'sched_waking' and f'pid={tid} ' in body:
        last_wake = t
print('off-cpu by prev_state (s):', {k: round(v, 3) for k, v in blocked.items()})
