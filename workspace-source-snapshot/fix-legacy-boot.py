from pathlib import Path

root = Path('/home/debian/osprey-port/lineage')

def change(path, old, new):
    file = root / path
    data = file.read_bytes()
    old = old.encode()
    if data.count(old) != 1:
        raise RuntimeError(f'Expected one match in {file}, found {data.count(old)}')
    file.write_bytes(data.replace(old, new.encode()))

change('bionic/libc/bionic/rename.cpp',
       '#include <fcntl.h>\n#include <stdio.h>\n',
       '#include <errno.h>\n#include <fcntl.h>\n#include <stdio.h>\n#include <sys/syscall.h>\n#include <unistd.h>\n')
change('bionic/libc/bionic/rename.cpp',
       'int rename(const char* old_path, const char* new_path) {\n'
       '  return renameat2(AT_FDCWD, old_path, AT_FDCWD, new_path, 0);\n'
       '}\n\n'
       'int renameat(int old_dir_fd, const char* old_path, int new_dir_fd, const char* new_path) {\n'
       '  return renameat2(old_dir_fd, old_path, new_dir_fd, new_path, 0);\n'
       '}\n',
       'int rename(const char* old_path, const char* new_path) {\n'
       '  return renameat(AT_FDCWD, old_path, AT_FDCWD, new_path);\n'
       '}\n\n'
       'int renameat(int old_dir_fd, const char* old_path, int new_dir_fd, const char* new_path) {\n'
       '  int result = renameat2(old_dir_fd, old_path, new_dir_fd, new_path, 0);\n'
       '  if (result == -1 && errno == ENOSYS) {\n'
       '    return static_cast<int>(syscall(__NR_renameat, old_dir_fd, old_path, new_dir_fd, new_path));\n'
       '  }\n'
       '  return result;\n'
       '}\n')
change('device/motorola/msm8916-common/system_prop.mk',
       '    ro.hardware.egl=adreno \\\r\n',
       '    ro.hardware.egl=adreno \\\r\n    service.sf.prime_shader_cache=false \\\r\n')
change('packages/modules/Connectivity/bpf/loader/netbpfload.rc',
       'service bpfloader /system/bin/false\n',
       'service bpfloader /system/bin/true\n')
change('packages/modules/Connectivity/bpf/loader/netbpfload.rc',
       '    reboot_on_failure reboot,netbpfload-missing\n',
       '    # No eBPF in the osprey kernel; continue booting without network BPF.\n')
change('packages/modules/Connectivity/bpf/loader/netbpfload.35rc',
       '    reboot_on_failure reboot,bpfloader-failed\n',
       '    # No hard reboot during the experimental osprey bring-up.\n')
