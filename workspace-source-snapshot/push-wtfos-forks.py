from pathlib import Path
import subprocess, os, json, urllib.request, urllib.error, time
root=Path('/home/debian/osprey-port/lineage')
helper='!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
env=dict(os.environ,GCM_INTERACTIVE='never',GIT_TERMINAL_PROMPT='0')
git=['git','-c','credential.helper=','-c','credential.helper='+helper]
credential=subprocess.check_output([*git,'credential','fill'],input='protocol=https\nhost=github.com\n\n',text=True,env=env)
fields=dict(line.split('=',1) for line in credential.splitlines() if '=' in line)
def api(endpoint,data=None):
    request=urllib.request.Request('https://api.github.com/'+endpoint,
        data=None if data is None else json.dumps(data).encode(),
        headers={'Authorization':'Bearer '+fields['password'],'Accept':'application/vnd.github+json',
                 'User-Agent':'osprey-port','Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=30) as response: return json.load(response)
repos=[('system/libhidl','LineageOS/android_system_libhidl'),
       ('packages/apps/Trebuchet','LineageOS/android_packages_apps_Trebuchet'),
       ('kernel/motorola/msm8916','chil360/android_kernel_motorola_msm8916')]
for path,upstream in repos:
    destination='Wtf-OS/'+upstream.split('/')[1]
    try: metadata=api('repos/'+destination)
    except urllib.error.HTTPError as error:
        if error.code != 404: raise RuntimeError('GitHub metadata error '+str(error.code)) from None
        print('Creating fork '+destination,flush=True)
        metadata=api('repos/'+upstream+'/forks',{'organization':'Wtf-OS','default_branch_only':False})
        time.sleep(3)
        metadata=api('repos/'+destination)
    assert metadata.get('permissions',{}).get('push'), 'No push permission: '+destination
    url='https://github.com/'+destination+'.git'
    remotes=subprocess.check_output(['git','remote'],cwd=root/path,text=True).splitlines()
    if 'wtfos' not in remotes: subprocess.run(['git','remote','add','wtfos',url],cwd=root/path,check=True)
    else: assert subprocess.check_output(['git','remote','get-url','wtfos'],cwd=root/path,text=True).strip()==url
    print('Pushing '+destination,flush=True)
    subprocess.run([*git,'push','wtfos','HEAD:refs/heads/lineage-22.1-wtfos'],cwd=root/path,env=env,check=True)
