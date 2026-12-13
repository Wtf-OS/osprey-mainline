from pathlib import Path
import subprocess
r=Path('/home/debian/osprey-port/lineage')
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/aurora-keyboard-20261003')
with (w/'framework-build.log').open('w') as log:
    ret=subprocess.run(['prebuilts/build-tools/linux-x86/bin/ninja','-j8','-f','out/combined-lineage_osprey.ninja','out/target/product/osprey/system/framework/framework.jar'],cwd=r,stdout=log,stderr=subprocess.STDOUT)
raise SystemExit(ret.returncode)
