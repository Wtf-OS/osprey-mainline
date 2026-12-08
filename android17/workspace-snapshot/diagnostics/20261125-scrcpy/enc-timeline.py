"""Per-frame timeline of the Codec2 encoder thread: python enc-timeline.py TRACE [from] [to]."""
import re, sys, collections
path = sys.argv[1]
lo = float(sys.argv[2]) if len(sys.argv) > 2 else 0
hi = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9
LINE = re.compile(r'^\s*(.+?)-(\d+)\s+\(\s*([\d-]+)\)\s+\[(\d+)\]\s+\S+\s+([\d.]+): (\w+): (.*)')
names = {}
stacks = collections.defaultdict(list)
slices = []          # (tid, start, dur, depth, name)
running = collections.defaultdict(float)
oncpu = {}
freq = collections.defaultdict(list)
for line in open(path, errors='replace'):
    m = LINE.match(line)
    if not m:
        continue
    comm, tid, cpu, t, ev, body = m.group(1), m.group(2), int(m.group(4)), float(m.group(5)), m.group(6), m.group(7)
    names.setdefault(tid, comm.strip())
    if ev == 'tracing_mark_write':
        if body.startswith('B|'):
            stacks[tid].append((body.split('|', 2)[2], t))
        elif body.startswith('E|') and stacks[tid]:
            n, b = stacks[tid].pop()
            if lo <= b <= hi:
                slices.append((tid, b, t - b, len(stacks[tid]), n))
    elif ev == 'sched_switch':
        pp = re.search(r'prev_comm=(.*?) prev_pid=(\d+)', body)
        np_ = re.search(r'next_comm=(.*?) next_pid=(\d+)', body)
        if pp and pp.group(2) in oncpu:
            s = oncpu.pop(pp.group(2))
            if lo <= t <= hi:
                running[pp.group(2)] += t - max(s, lo)
        if np_:
            names.setdefault(np_.group(2), np_.group(1))
            oncpu[np_.group(2)] = t
    elif ev == 'cpu_frequency' and lo <= t <= hi:
        f = re.search(r'state=(\d+) cpu_id=(\d+)', body)
        freq[int(f.group(2))].append(int(f.group(1)))
enc = [s for s in slices if names.get(s[0], '').startswith('EncodeComponent') or 'RgbToNv12' in names.get(s[0], '')]
by = collections.defaultdict(list)
for tid, b, d, depth, n in enc:
    key = re.sub(r'\d+', '#', n)[:60]
    by[(names[tid], key)].append(d * 1000)
print('slice stats (ms): thread | name | count median p90 max')
for (th, n), v in sorted(by.items(), key=lambda kv: -sum(kv[1]))[:25]:
    v.sort()
    print(f'{th[:16]:16} {n:60} {len(v):5} {v[len(v)//2]:7.2f} {v[int(len(v)*.9)]:7.2f} {v[-1]:7.2f}')
span = (min(s[1] for s in slices), max(s[1] for s in slices))
print('span', span)
tops = sorted(running.items(), key=lambda kv: -kv[1])[:15]
print('cpu time (s) top threads:')
for tid, v in tops:
    print(f'  {names.get(tid, tid)[:24]:24} {tid:>6} {v:7.3f}')
for c, v in sorted(freq.items()):
    print('cpu', c, 'freq changes', len(v), 'distinct', sorted(set(v))[:12])
