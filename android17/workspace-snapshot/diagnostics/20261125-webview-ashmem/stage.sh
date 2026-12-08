set -euo pipefail
cd ~/osprey-port/lineage
O=out/soong/.intermediates/system/core/libcutils/libcutils/android_arm_armv8-a_cortex-a53_shared/libcutils.so
D=/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/diagnostics/20261125-webview-ashmem
python3 $D/build-scoped.py libcutils-scoped libcutils $O | grep -vE '^\[' | tail -5 || true
ls -la $O
mkdir -p $D/new
cp $O $D/new/libcutils.so
(cd system/core && git diff) > $D/libcutils-memfd-sandbox.patch
cd $D/new && sha256sum libcutils.so > SHA256SUMS && cat SHA256SUMS
strings libcutils.so | grep -c 'readlink(%s)'
