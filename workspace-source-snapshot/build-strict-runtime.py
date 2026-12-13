from pathlib import Path
import subprocess, shutil
tree=Path('/home/debian/osprey-port/lineage')
out=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/strict-runtime')
out.mkdir(exist_ok=True)
targets=['out/target/product/osprey/system/lib/libprocessgroup.so','out/target/product/osprey/system/lib/libutils.so','out/target/product/osprey/system/bin/netd']
with (out/'build.log').open('w') as log:
    subprocess.run(['prebuilts/build-tools/linux-x86/bin/ninja','-j8','-d','keeprsp','-o','usesphonyoutputs=yes','-f','out/combined-lineage_osprey.ninja',*targets],cwd=tree,stdout=log,stderr=subprocess.STDOUT,check=True)
for target in targets: shutil.copyfile(tree/target,out/Path(target).name)
print('Strict runtime artifacts:',', '.join(Path(t).name for t in targets),flush=True)
