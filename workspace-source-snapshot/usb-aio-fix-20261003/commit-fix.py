from pathlib import Path
import subprocess
k = Path('/home/debian/osprey-port/lineage/kernel/motorola/msm8916')
subprocess.run(['git', 'diff', '--check'], cwd=k, check=True)
subprocess.run(['git', 'add', '--', 'drivers/usb/gadget/f_fs.c'], cwd=k, check=True)
subprocess.run(['git', 'commit', '-m', 'fix(usb): match FunctionFS cancellation to legacy AIO', '-m', 'Keep I/O buffers owned by the kiocb destructor until both completion and cancellation release their references. Wait for user copies before returning the io_cancel event, preserve the AIO core cancellation marker and release its extra callback reference. Handle synchronous vectored I/O without a cancel callback, bound transfers and allocate requests atomically under eps_lock.'], cwd=k, check=True)
print(subprocess.check_output(['git', 'status', '--short', '--branch'], cwd=k, text=True))
print(Path('/home/debian/osprey-port/lineage/out/target/product/osprey/obj/KERNEL_OBJ/include/generated/compile.h').read_text())
