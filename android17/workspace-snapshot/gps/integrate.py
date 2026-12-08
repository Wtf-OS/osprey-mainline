from pathlib import Path
import re, shutil
root=Path('/home/debian/osprey-port/lineage')
common=root/'device/motorola/msm8916-common'
out=common/'mainline-modem/gnss'; out.mkdir(exist_ok=True)
p=Path(__file__).parent
header=(root/'hardware/interfaces/gnss/aidl/default/Gnss.h').read_text()
methods=re.findall(r'ndk::ScopedAStatus\s+(\w+)\((.*?)\)\s*override;',header,re.S)
assert len(methods)>=27
body=(p/'gnss-body.inc').read_text()
for name,args in methods:
    if re.search(r'\b'+name+r'\(',body): continue
    # Unimplemented assistance/extensions report unsupported, never synthetic data.
    body+=f'    ndk::ScopedAStatus {name}({args}) override {{ return unsupported(); }}\n'
source='''#include <aidl/android/hardware/gnss/BnGnss.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <thread>
#include <time.h>
#include "qmi-loc.h"
namespace aidl::android::hardware::gnss {
class Gnss : public BnGnss {
public:
'''+body+'''};
}
int main() {
    // One binder thread serializes session changes; only the event reader runs concurrently.
    ABinderProcess_setThreadPoolMaxThreadCount(0);
    auto gnss=ndk::SharedRefBase::make<aidl::android::hardware::gnss::Gnss>();
    if (AServiceManager_addService(gnss->asBinder().get(),"android.hardware.gnss.IGnss/default")!=STATUS_OK) return 1;
    ABinderProcess_joinThreadPool();
    return 1;
}
'''
(out/'gnss.cpp').write_text(source)
shutil.copy2(p/'qmi-loc.h',out/'qmi-loc.h')
(out/'Android.bp').write_text('''cc_binary {
    name: "android.hardware.gnss-service.osprey",
    vendor: true,
    relative_install_path: "hw",
    defaults: ["gnss_use_latest_hal_aidl_ndk_shared"],
    shared_libs: ["libbinder_ndk", "liblog"],
    srcs: ["gnss.cpp"],
    cflags: ["-Wall", "-Wextra", "-Wno-unused-parameter"],
    init_rc: ["gnss-osprey.rc"],
    vintf_fragments: ["gnss-osprey.xml"],
}
''')
(out/'gnss-osprey.rc').write_text('''service vendor.gnss-osprey /vendor/bin/hw/android.hardware.gnss-service.osprey
    class hal
    user gps
    group gps radio
    seclabel u:r:hal_gnss_default:s0
    interface aidl android.hardware.gnss.IGnss/default
''')
(out/'gnss-osprey.xml').write_text('''<manifest version="1.0" type="device">
    <hal format="aidl"><name>android.hardware.gnss</name><version>7</version>
        <interface><name>IGnss</name><instance>default</instance></interface>
    </hal>
</manifest>
''')
mk=common/'mainline.mk';s=mk.read_text()
if 'android.hardware.gnss-service.osprey' not in s:
    s+='\nPRODUCT_PACKAGES += android.hardware.gnss-service.osprey\nPRODUCT_COPY_FILES += frameworks/native/data/etc/android.hardware.location.gps.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.location.gps.xml\n'
mk.write_text(s)
print('Standalone QMI LOC HAL source integrated; assistance and measurements unsupported')
