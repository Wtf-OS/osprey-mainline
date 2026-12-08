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
for name in ['android_build_soong','android_external_XMP-Toolkit-SDK','android_external_google-highway','android_external_skia','android_external_swiftshader']:
 try:
  r=api('repos/LineageOS/'+name);print(name, r['default_branch'])
 except urllib.error.HTTPError as e:print(name,e.code)