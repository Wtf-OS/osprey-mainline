from pathlib import Path
import hashlib
import shlex
import shutil
import subprocess
import sys
import struct

workspace = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
root = Path('/home/debian/osprey-port/lineage')
product = root / 'out/target/product/osprey'
output = workspace / 'launch-measurements/phone-matched-art'
arm = output / 'framework/arm'
arm.mkdir(parents=True, exist_ok=True)
inputs = output / 'inputs'
inputs.mkdir(exist_ok=True)
locations = (workspace / 'launch-measurements/phone-bootclasspath.txt').read_text(encoding='utf-8-sig').strip().split(':')
checks = dict((line.split()[1], line.split()[0]) for line in
              (workspace / 'launch-measurements/phone-art-classpath-sha256.txt').read_text(encoding='utf-8-sig').splitlines())
paths = []
for location in locations:
    source = product / location.lstrip('/')
    if not source.is_file():
        assert location.startswith('/system/'), location
        source = product / 'obj/PACKAGING/target_files_intermediates/lineage_osprey-target_files/SYSTEM' / location.removeprefix('/system/')
    assert hashlib.sha256(source.read_bytes()).hexdigest() == checks[location], location
    destination = inputs / source.name
    shutil.copyfile(source, destination)
    paths.append(str(destination))
boundary = next(i for i, loc in enumerate(locations) if loc.endswith('/core-icu4j.jar')) + 1
commands = (workspace / 'launch-measurements/boot-dex2oat-commands.txt').read_text().splitlines()
for index, line in enumerate(commands):
    if index == 0 and '--extension-only' in sys.argv:
        continue
    tokens = shlex.split(line)
    start = tokens.index('out/host/linux-x86/bin/dex2oatd')
    stop = next(i for i in range(start, len(tokens)) if tokens[i].startswith('$' + '('))
    args = tokens[start:stop]
    filtered = [args[0]]
    i = 1
    while i < len(args):
        arg = args[i]
        if arg == '--runtime-arg':
            value = args[i + 1]
            if not value.startswith(('-Xbootclasspath', '-Xgc:')):
                filtered += [arg, '-Xmx512m' if value.startswith('-Xmx') else value]
            i += 2
            continue
        if not arg.startswith(('--dex-file=', '--dex-location=', '--profile-file=',
                               '--oat-symbols=', '--oat-file=', '--oat-location=',
                               '--image=', '--boot-image=', '--compiler-filter=',
                               '--write-invocation-to=')):
            filtered.append(arg)
        i += 1
    name = 'boot' if index == 0 else 'boot-framework-adservices'
    # dex2oat appends the first extension JAR name to this base filename.
    output_name = 'boot'
    selected = range(boundary) if index == 0 else range(boundary, len(locations))
    filtered += [f'--dex-file={paths[i]}' for i in selected]
    filtered += [f'--dex-location={locations[i]}' for i in selected]
    filtered += [f'--image={arm / (output_name + ".art")}',
                 f'--write-invocation-to={output / (name + ".invocation")}',
                 f'--oat-file={arm / (output_name + ".oat")}',
                 '--oat-location=/system/framework/boot.oat',
                 '--runtime-arg', '-Xgc:CC',
                 '--compiler-filter=' + ('speed' if index == 0 else 'verify')]
    if index:
        filtered += [f'--boot-image={output / "framework/boot.art"}',
                     '--runtime-arg', '-Xbootclasspath:' + ':'.join(paths),
                     '--runtime-arg', '-Xbootclasspath-locations:' + ':'.join(locations)]
    if index:
        # Do not let ART auto-load an extension built for the old classpath.
        old_extension = arm / 'boot-framework-adservices.art'
        if old_extension.exists():
            old_extension.replace(output / 'previous-extension.art')
    print(f'Compiling {name} from phone-matching DEX files', flush=True)
    with (output / (name + '-build.log')).open('w') as log:
        result = subprocess.run(filtered, cwd=root, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        print((output / (name + '-build.log')).read_text()[-4000:])
        raise SystemExit(result.returncode)
for vdex in list(arm.glob('*.vdex')):
    if vdex.is_symlink():
        continue
    destination = output / 'framework' / vdex.name
    shutil.move(str(vdex), destination)
    vdex.symlink_to('../' + vdex.name)
print('Phone-matched boot ART compiled', flush=True)

def component_count(path):
    header = path.read_bytes()[:16]
    assert header[:4] == b'art\n', path
    return struct.unpack_from('<I', header, 12)[0]
assert component_count(arm / 'boot.art') == boundary
assert component_count(arm / 'boot-framework-adservices.art') == len(locations) - boundary
assert (arm / 'boot-framework-adservices.oat').is_file()
assert (output / 'framework/boot-framework-adservices.vdex').is_file()
print('Validated primary and extension component counts and runtime filenames', flush=True)


