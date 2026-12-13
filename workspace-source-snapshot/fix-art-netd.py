from pathlib import Path

root = Path('/home/debian/osprey-port/lineage')


def change(path, old, new):
    file = root / path
    data = file.read_text()
    if data.count(old) != 1:
        raise RuntimeError(f'Expected one match in {file}, got {data.count(old)}')
    file.write_text(data.replace(old, new))


change('frameworks/base/core/jni/AndroidRuntime.cpp',
       '    addOption("-Xjitsaveprofilinginfo");\n\n'
       '    parseRuntimeOption("dalvik.vm.jitprithreadweight",',
       '    if (property_get_bool("dalvik.vm.usejit", true)) {\n'
       '        addOption("-Xjitsaveprofilinginfo");\n'
       '    }\n\n'
       '    parseRuntimeOption("dalvik.vm.jitprithreadweight",')
change('build/make/target/product/runtime_libart.mk',
       '    dalvik.vm.usejit=true \\',
       '    dalvik.vm.usejit=false \\')
change('system/netd/server/Controllers.cpp',
       '        exit(1);\n'
       '    }\n'
       '    gLog.info("Enabling bandwidth control: %" PRId64 "us", s.getTimeAndResetUs());',
       '        // Legacy osprey kernel has no BPF iptables target.\n'
       '    }\n'
       '    gLog.info("Enabling bandwidth control: %" PRId64 "us", s.getTimeAndResetUs());')
