from pathlib import Path
import subprocess

repo = Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common')
path = repo / 'mainline.mk'
source = path.read_text()
for old, new in [('android.hardware.wifi.supplicant-service', 'wpa_supplicant'), ('android.hardware.wifi.hostapd-service', 'hostapd')]:
    assert source.count(old) == 1
    source = source.replace(old, new)
path.write_text(source)
subprocess.run(['git', '-C', str(repo), 'add', 'mainline.mk'], check=True)
subprocess.run(['git', '-C', str(repo), 'commit', '-m', 'build: select Android 16 AIDL Wi-Fi service modules'], check=True)
