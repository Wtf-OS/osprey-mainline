from pathlib import Path
import os,subprocess,json,urllib.request,urllib.error
helper='!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
env=dict(os.environ,GCM_INTERACTIVE='never',GIT_TERMINAL_PROMPT='0')
git=['git','-c','credential.helper=','-c','credential.helper='+helper]
c=subprocess.check_output(git+['credential','fill'],input='protocol=https\nhost=github.com\n\n',text=True,env=env)
f=dict(line.split('=',1) for line in c.splitlines() if '=' in line)
def api(endpoint):
 req=urllib.request.Request('https://api.github.com/'+endpoint,headers={'Authorization':'Bearer '+f['password'],'Accept':'application/vnd.github+json','User-Agent':'osprey-port'})
 with urllib.request.urlopen(req,timeout=30) as res:return json.load(res)
names=['android_build_soong','android_external_XMP-Toolkit-SDK','android_external_google-highway','android_external_skia','android_external_swiftshader','android_hardware_interfaces','android_packages_modules_Connectivity','android_manifest_wtfos','osprey-mainline']
for name in names:
 try:
  r=api('repos/Wtf-OS/'+name);print(name,'exists push='+str(r.get('permissions',{}).get('push')))
 except urllib.error.HTTPError as e:
  if e.code==404:print(name,'missing')
  else:raise RuntimeError(str(e.code)) from None