from pathlib import Path
import subprocess, json, sys

w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
frame_size = 1280 * 720
assert len(sys.argv) <= 2, 'Pass at most one bitstream path'
source = Path(sys.argv[1]) if len(sys.argv) == 2 else w / 'venus-baseline-30.h264'
result = subprocess.run(['ffmpeg', '-v', 'warning', '-i', str(source),
    '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True, check=True)
assert len(result.stdout) == frame_size * 30, len(result.stdout)
means = []
for i in range(30):
    frame = result.stdout[i * frame_size:(i + 1) * frame_size]
    sample = frame[::128]
    means.append(round(sum(sample) / len(sample), 2))
    limits = [(10, 30), (65, 95), (115, 145), (165, 205)]
    assert limits[i % 4][0] <= means[-1] <= limits[i % 4][1], (i, means[-1])
report = {'decoded_frames': 30, 'width': 1280, 'height': 720,
          'sampled_luma_means': means, 'decoder_warnings': result.stderr.decode()}
report_path = source.with_suffix('.decoded.json') if len(sys.argv) == 2 else w / 'venus-decoded-frames.json'
report_path.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
