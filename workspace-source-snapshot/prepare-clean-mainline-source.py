from pathlib import Path
import json, re, shutil, subprocess
root = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
stage = root/'mainline-probe'
out = root/'mainline-source'
assert not out.exists()
out.mkdir()
# Packaging and deployed runtime only; no historical build/patch/flash helpers.
files = {'package-permanent.py','prepare-android.py','repack-bluetooth-boot.py',
         'boot-native.sh','start-native-graphics.sh','adb-cmd.sh',
         'mainline-branches.json','source-revisions.json','bluetooth-vendor-manifest.xml'}
queue = list(files)
while queue:
    name = queue.pop()
    for dependency in re.findall(r'[\w-]+\.(?:sh|rc|c|h|xml|json|config|policy)',(stage/name).read_text()):
        if dependency not in files and (stage/dependency).is_file():
            files.add(dependency); queue.append(dependency)
assert len(files) <= 100
for name in sorted(files): shutil.copyfile(stage/name,out/name)
heads=[]
for item in json.loads((stage/'mainline-branches.json').read_text()):
    head=subprocess.check_output(['git','-C',item['path'],'rev-parse','HEAD'],text=True).strip()
    heads.append({'path':item['path'],'branch':'lineage-22.1-mainline','commit':head})
(out/'component-revisions.json').write_text(json.dumps(heads,indent=2)+'\n')
(out/'README.md').write_text('''# Osprey Android 15 mainline

Curated source package through v56. Component commits are pinned in
component-revisions.json, all on lineage-22.1-mainline. This is a new clean
repository: the historical probe repository and its earlier commits are not
part of the publication.

Included: boot/package generation and its local source dependencies. Excluded:
historical build/patch helpers, benchmark probes, experiment logs, flash
execution scripts, binary artifacts and phone backups. Generated TWRP ZIPs
still contain an installer; the user chooses whether to flash them.

The scripts currently use the original workstation paths under
/home/debian/osprey-port and .../osprey/mainline-probe. That directory remains
the artifact staging area. Compiled kernels, HALs, libraries, firmware and
the original ROM are external inputs; this source package alone cannot build
a complete ROM from nothing. Do not run prepare-android.py without those
inputs: it recreates its dedicated ramdisk work directory.

Runtime compatibility fixes: upstream processgroup/RefBase error handling and
strict netd BPF/bandwidth initialization have been restored in source. The
phone still runs the earlier binaries until a rebuild and deployment.
These source changes have not been build- or boot-verified yet.

Camera, ISP, charging and kernel hardware support remain experimental.
Wi-Fi transition networks use WPA2; WPA3-only support is still absent.
''')
(out/'.gitignore').write_text('*.img\n*.gz\n*.zip\n*.apk\n*.so\n*.ko\n*.log\n__pycache__/\n')
print('Curated files:',len(files),flush=True)
print('\n'.join(sorted(files)),flush=True)
def git(*args): return subprocess.check_output(['git','-C',str(out),*args],text=True)
print(git('init','-b','lineage-22.1-mainline'))
git('config','core.autocrlf','false'); git('config','core.fileMode','false')
git('add','--',*sorted(files),'component-revisions.json','README.md','.gitignore')
print(git('commit','-m','feat(mainline): add curated osprey runtime packaging','-m','Publish only boot/package sources and runtime dependencies.\nHistorical probe and flash execution helpers remain in the local archive.\nPin component revisions including strict runtime and netd fixes.'))
