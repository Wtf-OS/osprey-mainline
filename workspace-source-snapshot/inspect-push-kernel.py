from pathlib import Path
import subprocess
root=Path('/home/debian/osprey-port/lineage')
for name in ['system/libhidl','device/motorola/osprey','packages/apps/Trebuchet','kernel/motorola/msm8916','frameworks/base']:
    print('\nREPO '+name, flush=True)
    for args in [['remote','-v'],['branch','-vv']]:
        subprocess.run(['git',*args],cwd=root/name,check=True)
subprocess.run(['git','diff','--','drivers/usb/gadget/f_fs.c'],cwd=root/'kernel/motorola/msm8916',check=True)
