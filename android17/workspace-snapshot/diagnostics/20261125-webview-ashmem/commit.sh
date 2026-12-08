set -euo pipefail
cd ~/osprey-port/lineage/system/core
git status --short
[ "$(git status --short)" = " M libcutils/ashmem-dev.cpp" ] || { echo "unexpected changes"; exit 1; }
git add libcutils/ashmem-dev.cpp
git -c user.name=MrBoombastic -c user.email=contact@amroz.xyz commit -q \
  -m "fix(libcutils): recognise memfd when the sandbox blocks readlink" \
  -m "Kernels without ashmem rely on memfd, but is_memfd_fd identified memfds only
through readlink(/proc/self/fd/N), which the WebView renderer sandbox denies.
Every ashmem_valid/get_size call then fell through to the missing ashmem
device, and the renderer retried in a loop that logged hundreds of thousands
of errors and stalled the 1 GB osprey for minutes.

When readlink is denied, rely on the F_GET_SEALS check, which only shmem files
pass and which still requires the grow/shrink seals. Report the missing ashmem
device once instead of on every call.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git log --oneline -2; git branch --show-current; git status --short | wc -l
