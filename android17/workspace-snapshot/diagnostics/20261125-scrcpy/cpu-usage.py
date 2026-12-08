"""Per-thread CPU time from sched_switch in an atrace text file: python cpu-usage.py TRACE [from to]."""
import collections, re, sys
SW = re.compile(r'\[(\d+)\]\s+\S+\s+([\d.]+): sched_switch: prev_comm=(.*?) prev_pid=(\d+) .*?==> next_comm=(.*?) next_pid=(\d+)')
FREQ = re.compile(r'\s([\d.]+): cpu_frequency: state=(\d+) cpu_id=(\d+)')
lo, hi = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, 1e12)
running = {}
total = collections.Counter()
tgid = {}
freqs = collections.Counter()
lastf = {}
first = last = None
for line in open(sys.argv[1], errors='replace'):
    f = FREQ.search(line)
    if f:
        t, s, c = float(f.group(1)), int(f.group(2)), f.group(3)
        if c in lastf and lo <= t <= hi:
            freqs[lastf[c][1]] += t - max(lastf[c][0], lo)
        lastf[c] = (t, s)
        continue
    m = SW.search(line)
    if not m:
        continue
    cpu, t = m.group(1), float(m.group(2))
    if t < lo or t > hi:
        continue
    first = first if first is not None else t
    last = t
    if cpu in running:
        name, start = running[cpu]
        total[name] += t - start
    running[cpu] = (f'{m.group(5)}-{m.group(6)}', t)
span = last - first
print(f'span {span:.2f}s, 4 CPUs = {4*span:.2f} cpu-s')
for name, value in total.most_common(25):
    print(f'{100*value/span:6.1f}% of one CPU  {name}')
if freqs:
    s = sum(freqs.values())
    print('freq residency:', {k: f'{100*v/s:.0f}%' for k, v in sorted(freqs.items())})
