from pathlib import Path
import subprocess,json,os,concurrent.futures
base=Path('/home/debian/osprey-port'); stage=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port')
components={'device/motorola/osprey':'android_device_motorola_osprey','device/motorola/msm8916-common':'android_device_motorola_msm8916-common','external/drm_hwcomposer':'android_external_drm_hwcomposer','external/mesa3d':'android_external_mesa3d','external/minigbm':'android_external_minigbm','external/wpa_supplicant_8':'android_external_wpa_supplicant_8','frameworks/base':'android_frameworks_base','frameworks/native':'android_frameworks_native','frameworks/opt/net/wifi':'android_frameworks_opt_net_wifi','hardware/qcom/wlan':'android_hardware_qcom_wlan','hardware/interfaces':'android_hardware_interfaces','packages/modules/Connectivity':'android_packages_modules_Connectivity','system/memory/lmkd':'android_system_memory_lmkd'}
items=[{'path':str(base/'lineage'/p),'project':p,'repository':'Wtf-OS/'+r} for p,r in components.items()]
items += [{'path':str(base/'linux-mainline-osprey'),'project':'kernel/mainline','repository':'Wtf-OS/android_kernel_motorola_msm8916_mainline'},{'path':str(base/'libcamera-osprey'),'project':'external/libcamera','repository':'Wtf-OS/libcamera-osprey'}]
helper='!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
git=['git','-c','credential.helper=','-c','credential.helper='+helper]
env=dict(os.environ,GCM_INTERACTIVE='never',GIT_TERMINAL_PROMPT='0')
def push(x):
 x['commit']=subprocess.check_output(['git','-C',x['path'],'rev-parse','HEAD'],text=True).strip()
 url='https://github.com/'+x['repository']+'.git'
 r=subprocess.run(git+['-C',x['path'],'push',url,'HEAD:refs/heads/lineage-24.0-mainline'],env=env,text=True,capture_output=True)
 x['ok']=r.returncode==0
 x['output']=(r.stdout+r.stderr)[-3500:]
 if x['ok']:
  remote=subprocess.check_output(git+['-C',x['path'],'ls-remote',url,'refs/heads/lineage-24.0-mainline'],env=env,text=True).split()[0]
  assert remote==x['commit'],x['repository']
  x['verified']=True
 print(x['repository'], 'verified' if x['ok'] else 'FAILED',flush=True)
 return x
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(push,items))
(stage/'published-components.json').write_text(json.dumps(results,indent=2)+'\n')
for x in results:
 if not x['ok']:print(x['repository'],x['output'])