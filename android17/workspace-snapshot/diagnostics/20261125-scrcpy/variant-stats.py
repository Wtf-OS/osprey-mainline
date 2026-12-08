"""Slice stats for codec threads: python variant-stats.py TRACE."""
import re, sys, collections
LINE = re.compile(r'^\s*(.+?)-(\d+)\s+\(\s*([\d-]+)\)\s+\[(\d+)\]\s+\S+\s+([\d.]+): (\w+): (.*)')
stacks = collections.defaultdict(list); stats = collections.defaultdict(list); names = {}
for line in open(sys.argv[1], errors='replace'):
    m = LINE.match(line)
    if not m or m.group(6) != 'tracing_mark_write': continue
    tid, t, body = m.group(2), float(m.group(5)), m.group(7)
    names[tid] = m.group(1).strip()
    if body.startswith('B|'):
        stacks[tid].append((body.split('|', 2)[2], t))
    elif body.startswith('E|') and stacks[tid]:
        n, b = stacks[tid].pop()
        if any(k in n for k in ('ABGRToNV12', 'convertBlock', 'onConvertDone', 'queueTask', 'fetchOutputBlock', 'reportWork', 'encode', 'lock')):
            stats[(names[tid][:16], n)].append((t - b) * 1000)
for (th, n), v in sorted(stats.items(), key=lambda kv: (kv[0][1])):
    v.sort()
    print(f'{th:16} {n:24} n={len(v):4} median {v[len(v)//2]:6.2f}  p25 {v[len(v)//4]:6.2f}  p75 {v[3*len(v)//4]:6.2f}  max {v[-1]:7.2f}')
