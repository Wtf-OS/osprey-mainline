"""Time-weighted CPU frequency inside a named slice vs overall: python freq-during.py TRACE NAME."""
import re, sys, collections, bisect
path, target = sys.argv[1], sys.argv[2]
LINE = re.compile(r'^\s*(.+?)-(\d+)\s+\(\s*([\d-]+)\)\s+\[(\d+)\]\s+\S+\s+([\d.]+): (\w+): (.*)')
fchg = []  # (t, freq) for cpu0 (shared cluster clock)
stacks = collections.defaultdict(list); spans = []
for line in open(path, errors='replace'):
    m = LINE.match(line)
    if not m: continue
    tid, t, ev, body = m.group(2), float(m.group(5)), m.group(6), m.group(7)
    if ev == 'cpu_frequency':
        f = re.search(r'state=(\d+) cpu_id=0', body)
        if f: fchg.append((t, int(f.group(1))))
    elif ev == 'tracing_mark_write':
        if body.startswith('B|'): stacks[tid].append((body.split('|', 2)[2], t))
        elif body.startswith('E|') and stacks[tid]:
            n, b = stacks[tid].pop()
            if n == target: spans.append((b, t))
ts = [t for t, _ in fchg]
def weighted(a, b):
    acc = collections.Counter()
    i = max(bisect.bisect_right(ts, a) - 1, 0)
    t = a
    while t < b:
        nxt = ts[i + 1] if i + 1 < len(ts) else b
        end = min(nxt, b)
        acc[fchg[i][1]] += end - t
        t = end; i += 1
        if i >= len(ts): acc[fchg[-1][1]] += b - t; break
    return acc
inside = collections.Counter()
for a, b in spans: inside += weighted(a, b)
overall = weighted(spans[0][0], spans[-1][1])
for label, acc in (('inside ' + target, inside), ('whole span', overall)):
    tot = sum(acc.values())
    mean = sum(f * d for f, d in acc.items()) / tot
    print(label, f'mean {mean/1000:.0f} MHz', ' '.join(f'{f//1000}:{100*d/tot:.0f}%' for f, d in sorted(acc.items())))
