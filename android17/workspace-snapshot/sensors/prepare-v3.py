from pathlib import Path
p=Path(__file__).parent
f=p/'prepare-boot.py';s=f.read_text().replace("(p/'boot-sensors-v1.img').write_bytes(boot)","(p/'boot-sensors-v3.img').write_bytes(boot)")
s=s.replace("'base_boot_sha256': base_sha", "'base_boot_sha256': hashlib.sha256((p/'boot-sensors-v1.img').read_bytes()).hexdigest()")
s=s.replace("'change': 'Enable SPI3 and Osprey STML0xx wiring; identical kernel and lk2nd'", "'change': 'Add GPIO52 sensorhub wake IRQ; identical kernel and lk2nd'")
f.write_text(s)
f=p/'prepare-install.py';s=f.read_text().replace('boot-sensors-v1.img','boot-sensors-v3.img').replace('osprey-a17-navigation-sensors-v2.zip','osprey-a17-navigation-sensors-v3.zip');f.write_text(s)
