from pathlib import Path
import subprocess
root = Path('/home/debian/osprey-port/lineage')
workspace = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
with (workspace / 'aurora-keyboard-20261003/services-build.log').open('w') as log:
    result = subprocess.run(['prebuilts/build-tools/linux-x86/bin/ninja', '-j8', '-f',
                             'out/combined-lineage_osprey.ninja',
                             'out/target/product/osprey/system/framework/services.jar'],
                            cwd=root, stdout=log, stderr=subprocess.STDOUT)
raise SystemExit(result.returncode)

