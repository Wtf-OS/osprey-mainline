from pathlib import Path
import json,subprocess,shutil,xml.etree.ElementTree as ET
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey');source=w/'mainline-source';d=w/'manifest-docs';a=source/'android17'
git=['git','-c','core.autocrlf=false','-c','core.fileMode=false']
def run(p,*args):return subprocess.check_output([*git,'-C',str(p),*args],text=True).strip()
for name in ['build-probe.sh']:
 p=a/'sensors'/name
 if p.exists():p.unlink()
(a/'README.md').write_text('''# Osprey Android 17 mainline checkpoint

LineageOS 24.0 / Android 17 / SDK 37, `cp2a`, ARM32 userspace and Linux 7
ARM64. Sources use `lineage-24.0-mainline`; A15 legacy and A16 mainline remain
on their existing branches.

## Published inputs

- `component-revisions.json`: 15 verified Wtf-OS repository commits, including
  the device trees, graphics, Wi-Fi, BPF integration, kernel and libcamera.
- `patch-components.json` and `patches/`: Soong, XMP Toolkit, Highway, Skia and
  SwiftShader changes. No repositories were created for these dependencies.
- `pinned-manifest.xml`: exact Android source revisions. The five patch-only
  projects are pinned to their upstream base, not to unpublished commits.
- `kernel.config`: the configuration used for the current module build.
- `modem/` and `sensors/`: integration/packaging references and hash records.

After syncing the pinned manifest, apply each patch in the listed order:

```sh
git -C build/soong am /path/to/osprey-mainline/android17/patches/build_soong/*.patch
```

Repeat for all five paths from `patch-components.json`. Check the local HEAD
against the recorded base before applying. The kernel and libcamera are
separate checkouts at the commits in `component-revisions.json`.

## Current hardware state

The port boots to Android. USB ADB, Wi-Fi Internet, GPU display, audio,
Bluetooth, cameras, accelerometer, light, proximity and magnetometer have
had hardware checks during development; a full regression suite has not run.
Power suspend/resume uses s2idle. Brightness changes and Power wake no longer
flicker in the latest physical check after removing live DSI PLL retuning.
Charging resumed after the checked wake cycles.

Radio exposes modem/baseband and SIM state without an inserted SIM. Calls,
SMS and mobile data are not validated. RMTFS uses a RAM shadow for EFS writes.
The port remains experimental and uses permissive SELinux/software KeyMint.
Camera quality, video and standby power still need further validation.

## Build/package limits

This is a source checkpoint, not a ROM download or an unattended flash recipe.
Packaging scripts retain the development workspace paths and expect external
boot images, lk2nd, firmware, matched modules and previous package manifests.
Those images, built modules, private device logs and captures are not included.
The module manifests record the actual installed build, whose release suffix
predates committing its formerly dirty sources. Rebuild all kernel modules
with the same configuration/release before creating a new boot/system pair.
`replay-results.json` records changes already provided or removed by A17.
The A16 sources and artifacts are not overwritten by this checkpoint.
''')
(source/'README.md').write_text('''# Osprey mainline source checkpoints

Experimental Motorola Moto G3 2015 ports with ARM32 Android on ARM64 Linux 7.

- Android 17 / LineageOS 24.0: `lineage-24.0-mainline`, see
  [android17/README.md](android17/README.md).
- Android 16 / LineageOS 23.2: `lineage-23.2-mainline`, see
  [android16/README.md](android16/README.md).

Select matching component revisions and patches for the intended variant.
Kernel, firmware, modules and boot-package inputs remain external; this repo
alone is not a complete flashable ROM. Historical scripts outside the version
folders do not describe the current Android 17 packaging workflow.
''')
if run(d,'branch','--show-current')!='lineage-24.0-mainline':run(d,'switch','-c','lineage-24.0-mainline')
variants=json.loads((d/'variants.json').read_text());variants['variants']=[v for v in variants['variants'] if v['id']!='a17-mainline']
variants['variants'].append({'id':'a17-mainline','name':'WtfOS osprey Android 17 mainline','android':'17','lineageos':'24.0','kernel':'Linux 7 mainline','kernel_arch':'arm64','userspace_arch':'arm','source_branch':'lineage-24.0-mainline','base_revision':'lineage-24.0','build_release':'cp2a','source_checkpoint':'https://github.com/Wtf-OS/osprey-mainline/tree/lineage-24.0-mainline','manifest':'a17.xml','standalone_build_manifest':False,'status':'experimental','external_inputs':['kernel','libcamera build','lk2nd','firmware','boot/package assets'],'patch_only_dependencies':['build/soong','external/XMP-Toolkit-SDK','external/google-highway','external/skia','external/swiftshader']})
(d/'variants.json').write_text(json.dumps(variants,indent=2)+'\n')
shutil.copy2(a/'pinned-manifest.xml',d/'a17.xml')
s=(d/'README.md').read_text().replace('Both variants are experimental device ports.','All variants are experimental device ports.')
row='| A17 mainline | Android 17 / LineageOS 24.0 | Linux 7 mainline | ARM 32-bit on an ARM64 kernel | `lineage-24.0-mainline` |\n'
needle='| A16 mainline | Android 16 / LineageOS 23.2 | Linux 7 mainline | ARM 32-bit on an ARM64 kernel | `lineage-23.2-mainline` |\n'
if row not in s:s=s.replace(needle,needle+row)
s+='''
## Android 17 mainline ROM

The A17 port boots on osprey. Source commits are published separately on
`lineage-24.0-mainline`. [a17.xml](a17.xml) pins the Android checkout;
[osprey-mainline/android17](https://github.com/Wtf-OS/osprey-mainline/tree/lineage-24.0-mainline/android17)
records the separate kernel/libcamera inputs and five patch-only dependencies.

```sh
repo init -u https://github.com/Wtf-OS/android_manifest_wtfos -b lineage-24.0-mainline -m a17.xml --git-lfs
repo sync
```

Apply the five dependency patches from the source checkpoint after sync.
This manifest does not supply generated kernel modules, lk2nd or boot-package
assets. Follow the checkpoint notes before building or packaging; this is not
a complete one-command build. Radio without SIM is available for bring-up,
but cellular calls/data are untested. Suspend is s2idle; display PLL retuning
is fixed in the latest brightness/wake check. SELinux remains permissive and
KeyMint is software-only. Camera quality and long-term stability are experimental.
'''
(d/'README.md').write_text(s)
for p,files,msg in [(source,['README.md','android17'],'docs(a17): publish source pins, dependency patches and hardware checkpoint'),(d,['README.md','variants.json','a17.xml'],'docs(manifest): declare the Android 17 mainline variant')]:
 run(p,'add','--',*files)
 print(run(p,'diff','--cached','--stat'),flush=True)
 print(run(p,'commit','-m',msg),flush=True)