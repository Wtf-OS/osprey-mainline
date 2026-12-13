import re
from pathlib import Path

trace = Path(__file__).parent / 'launch-measurements/calculator-atrace.txt'
pid = 7791
running_since = None
waiting_since = None
waiting_state = None
runtime = 0.0
waits = []
for line in trace.read_text().splitlines():
    m = re.search(r'(\d+\.\d+): sched_switch: prev_comm=(.*?) prev_pid=(\d+) .*?prev_state=(\S+) ==> next_comm=(.*?) next_pid=(\d+)', line)
    if not m:
        continue
    ts, prev, state, nxt = float(m[1]), int(m[3]), m[4], int(m[6])
    if prev == pid:
        if running_since is not None:
            runtime += ts - running_since
        running_since = None
        waiting_since, waiting_state = ts, state
    if nxt == pid:
        if waiting_since is not None:
            waits.append((ts - waiting_since, waiting_state, waiting_since, ts))
        waiting_since = None
        running_since = ts
print(f'Main thread CPU: {runtime:.3f}s')
for state in sorted({x[1] for x in waits}):
    print(f'Off CPU after state {state}: {sum(x[0] for x in waits if x[1] == state):.3f}s')
print('Longest off CPU intervals (state at switch out; sleeping may become runnable):')
for duration, state, start, end in sorted(waits, reverse=True)[:12]:
    print(f'{duration:.3f}s state={state} {start:.6f}..{end:.6f}')
