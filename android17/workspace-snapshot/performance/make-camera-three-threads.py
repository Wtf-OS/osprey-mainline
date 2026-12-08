from pathlib import Path
p=Path('android17-port/performance');s=(p/'camera-before-three-threads.yaml').read_text();assert s.count('threads: 4')==1;(p/'camera-three-threads.yaml').write_text(s.replace('threads: 4','threads: 3'))
