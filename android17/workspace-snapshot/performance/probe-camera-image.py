import json,subprocess
from pathlib import Path
s=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/probe-camera-save.py').read_text()
exec(s[s.index('r=Path('):])
