from pathlib import Path
import re

root = Path(__file__).resolve().parent
pattern = r'osprey stream timing (\d+)x(\d+) init=(\d+) us total=(\d+) us'
warm = [tuple(map(int, match)) for match in re.findall(
    pattern, (root / 'camera-init-once.dmesg').read_text())][-7:]
cold = [tuple(map(int, match)) for match in re.findall(
    pattern, (root / 'camera-init-cold.dmesg').read_text())][-1]
assert any(init < 10 and total < 50000 for _, _, init, total in warm), warm
assert any(width == 4160 and init < 10 for width, _, init, _ in warm), warm
assert cold[2] > 100000, cold
print('Warm preview/full-resolution modes skip firmware; cold reopen initializes again.')
