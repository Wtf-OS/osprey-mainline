from pathlib import Path
p=Path('android17-port/performance/install-camera-thread-trial.sh');p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n').replace(b'\r',b''))
p=Path('android17-port/performance/camera-three-threads.yaml');p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
