from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port')
git=['git','-c','core.autocrlf=false','-c','core.fileMode=false']
def run(p,*args):return subprocess.run([*git,'-C',str(p),*args],check=True,text=True,capture_output=True).stdout.strip()
def commit(p,files,msg):
 run(p,'add','--',*files)
 r=subprocess.run([*git,'-C',str(p),'diff','--cached','--quiet'])
 if r.returncode==1:print(run(p,'commit','-m',msg),flush=True)
 elif r.returncode:raise RuntimeError('diff failed')
k=base/'linux-mainline-osprey'
branch=run(k,'branch','--show-current')
if branch=='lineage-23.2-mainline':run(k,'switch','-c','lineage-24.0-mainline')
else:assert branch=='lineage-24.0-mainline'
commit(k,['drivers/gpu/drm/msm/dsi/dsi_host.c'],'fix(dsi): avoid retuning the live PLL during commands')
files=run(k,'diff','--name-only').splitlines()+['arch/arm64/configs/osprey-sensors.config','drivers/misc/stml0xx-accel.c']
commit(k,files,'feat(osprey): add sensors, suspend and display interconnect support')
p=base/'lineage/device/motorola/msm8916-common'
commit(p,['Android.bp','mainline.mk','mainline-boot/osprey-hardware.sh','mainline-modem','mainline-sensors'],'feat(osprey): integrate Android 17 radio and sensors HALs')
p=base/'lineage/device/motorola/osprey'
commit(p,['device.mk','rro_overlays/OspreyMainlineFrameworkOverlay'],'fix(osprey): enable navigation and automatic brightness')
p=base/'lineage/hardware/interfaces'
if not run(p,'branch','--show-current'):run(p,'switch','-c','lineage-24.0-mainline')
commit(p,['sensors/aidl/default/Android.bp'],'build(sensors): expose shared AIDL service sources for osprey')
p=base/'lineage/packages/modules/Connectivity'
commit(p,['bpf/netd/BpfHandler.cpp'],'fix(bpf): honor osprey compat getsockopt hook behavior')
p=base/'libcamera-osprey'
if run(p,'branch','--show-current')=='lineage-23.2-mainline':run(p,'switch','-c','lineage-24.0-mainline')
print('All pending Android 17 source changes committed',flush=True)