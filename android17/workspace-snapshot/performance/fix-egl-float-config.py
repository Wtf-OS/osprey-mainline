from pathlib import Path
import io
import shutil
import subprocess
import tarfile

root = Path.home() / 'osprey-port'
mesa = root / 'lineage/external/mesa3d'
build = root / 'mesa-freedreno-arm'
source = root / 'mesa-egl-compat-src'
relative = 'src/egl/drivers/dri2/platform_android.c'

def patch(path):
    text = path.read_text()
    anchor = '   droid_add_configs_for_visuals(disp);\n'
    replacement = anchor + '''
   /* Advertise float pixels only when Android has a matching window config. */
   disp->Extensions.EXT_pixel_format_float = EGL_FALSE;
   for (int i = 0; i < _eglGetArraySize(disp->Configs); i++) {
      const _EGLConfig *config = disp->Configs->Elements[i];
      if (config->ComponentType == EGL_COLOR_COMPONENT_TYPE_FLOAT_EXT &&
          (config->SurfaceType & EGL_WINDOW_BIT)) {
         disp->Extensions.EXT_pixel_format_float = EGL_TRUE;
         break;
      }
   }
'''
    assert text.count(anchor) == 1
    if replacement not in text:
        text = text.replace(anchor, replacement)
    if '#include "eglarray.h"' not in text:
        assert '#include "eglglobals.h"' in text
        text = text.replace('#include "eglglobals.h"', '#include "eglglobals.h"\n#include "eglarray.h"')
    path.write_text(text)

# Installed GPU libraries are 24.3; keep EGL's internal ABI matched to them.
if not (source / relative).exists():
    source.mkdir(exist_ok=True)
    archive = subprocess.check_output(['git', '-C', str(mesa), 'archive', 'c7b9082a38'])
    with tarfile.open(fileobj=io.BytesIO(archive)) as files:
        files.extractall(source, filter='data')
patch(mesa / relative)
patch(source / relative)
ninja = root / 'lineage/prebuilts/build-tools/linux-x86/bin/ninja'
obj = 'src/egl/libEGL.so.p/drivers_dri2_platform_android.c.o'
commands = subprocess.check_output([str(ninja), '-C', str(build), '-t', 'commands', obj], text=True)
compile_command = commands.splitlines()[-1]
assert relative in compile_command
compile_command = compile_command.replace('../lineage/external/mesa3d', str(source))
subprocess.run(compile_command, shell=True, cwd=build, check=True)
commands = subprocess.check_output([str(ninja), '-C', str(build), '-t', 'commands', 'src/egl/libEGL.so'], text=True)
link_command = commands.splitlines()[-1]
assert '-o src/egl/libEGL.so' in link_command
subprocess.run(link_command, shell=True, cwd=build, check=True)
destination = root / 'lineage/device/motorola/msm8916-common/gpu/libEGL_adreno.so'
shutil.copyfile(build / 'src/egl/libEGL.so', destination)
subprocess.run(['patchelf', '--set-soname', destination.name, '--set-rpath', '$ORIGIN', str(destination)], check=True)
subprocess.run([str(root / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-readelf'), '-d', str(destination)], check=True)
print('EGL float capability fixed; retained installed Mesa 24.3 ABI')
