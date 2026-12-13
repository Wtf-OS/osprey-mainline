import subprocess, os, urllib.request, urllib.error, json
helper='!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
env=dict(os.environ,GCM_INTERACTIVE='never',GIT_TERMINAL_PROMPT='0')
credential=subprocess.check_output(['git','-c','credential.helper=','-c','credential.helper='+helper,'credential','fill'],input='protocol=https\nhost=github.com\n\n',text=True,env=env)
fields=dict(line.split('=',1) for line in credential.splitlines() if '=' in line)
for name in ['android_system_libhidl','android_packages_apps_Trebuchet','android_kernel_motorola_msm8916']:
    request=urllib.request.Request('https://api.github.com/repos/Wtf-OS/'+name,headers={'Authorization':'Bearer '+fields['password'],'User-Agent':'osprey-port'})
    try:
        with urllib.request.urlopen(request,timeout=20) as response: metadata=json.load(response)
        print(name,'exists','push='+str(metadata.get('permissions',{}).get('push')))
    except urllib.error.HTTPError as error:
        print(name,'HTTP',error.code)
