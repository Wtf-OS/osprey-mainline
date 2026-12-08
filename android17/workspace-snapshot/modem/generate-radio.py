"""Generate explicit unsupported replies from frozen AOSP Radio AIDL contracts."""
from pathlib import Path
import re
from radio_methods import custom_methods

root = Path.home()/'osprey-port/lineage'
out = root/'device/motorola/msm8916-common/mainline-modem/radio'
out.mkdir(exist_ok=True)
def write(path, value):
    if not path.exists() or path.read_text() != value:
        path.write_text(value)
write(out/'radio-backend.h', Path(__file__).with_name('radio-backend.h').read_text())
for name in ['qmi-backend.h', 'radio-network.h', 'qmi-uim.h', 'radio-sim.h']:
    write(out/name, Path(__file__).with_name(name).read_text())
api = root/'hardware/interfaces/radio/aidl/aidl_api'
parts = ['config', 'modem', 'sim', 'network', 'data', 'messaging', 'voice']

def methods(path):
    s = re.sub(r'/\*.*?\*/', '', path.read_text(), flags=re.S)
    return [(name, [] if not args.strip() else [arg.strip() for arg in args.split(',')])
            for name, args in re.findall(r'oneway void (\w+)\((.*?)\);', s, re.S)]

def cpp_type(t):
    nullable = '@nullable ' in t
    t = t.replace('@nullable ', '')
    array = t.endswith('[]')
    if array:
        if t == 'byte[]':
            return 'const std::vector<uint8_t>&'
        return 'const std::vector<'+cpp_type(t[:-2]).removeprefix('const ').removesuffix('&')+'>&'
    if t in {'int':'int32_t', 'long':'int64_t', 'byte':'int8_t', 'boolean':'bool', 'float':'float', 'double':'double'}:
        return {'int':'int32_t', 'long':'int64_t', 'byte':'int8_t', 'boolean':'bool', 'float':'float', 'double':'double'}[t]
    if t == 'String':
        return 'const std::string&'
    assert t.startswith('android.hardware.radio.'), t
    stem = t.split('.')[-1]
    file = api/'.'.join(t.split('.')[:-1])/'4'/Path(*t.split('.')).with_suffix('.aidl')
    # Shared radio enums have their own versioned API.
    if not file.exists():
        file = api/'.'.join(t.split('.')[:3])/'1'/Path(*t.split('.')).with_suffix('.aidl')
    assert file.exists(), file
    typename = '::aidl::'+t.replace('.', '::')
    if re.search(r'\benum\s+'+stem+r'\b', file.read_text()):
        return typename
    if stem.startswith('IRadio'):
        return 'const std::shared_ptr<'+typename+'>&'
    if nullable:
        return 'const std::optional<'+typename+'>&'
    return 'const '+typename+'&'

text = '''// Generated from frozen AOSP AIDL V4; edit generate-radio.py and radio-backend.h.
#include "radio-backend.h"
#include "radio-network.h"
#include "radio-sim.h"
#include <csignal>
#include <pthread.h>
using ndk::ScopedAStatus;
namespace radio = aidl::android::hardware::radio;
static radio::RadioResponseInfo info(int32_t serial, radio::RadioError error) {
    return {.type=radio::RadioResponseType::SOLICITED, .serial=serial, .error=error};
}
'''
xml = '<manifest version="1.0" type="device">\n'
libs = ['libbase', 'libbinder_ndk', 'android.hardware.radio-V4-ndk']
for part in parts:
    cls = 'Radio'+part.capitalize()
    directory = api/('android.hardware.radio.'+part)/'4'/Path('android/hardware/radio')/part
    req = methods(directory/('I'+cls+'.aidl'))
    resp = dict(methods(directory/('I'+cls+'Response.aidl')))
    namespace = '::aidl::android::hardware::radio::'+part
    text += f'#include <aidl/android/hardware/radio/{part}/Bn{cls}.h>\n#include <aidl/android/hardware/radio/{part}/I{cls}Response.h>\n#include <aidl/android/hardware/radio/{part}/I{cls}Indication.h>\n'
    text += f'class {cls} final : public {namespace}::Bn{cls} {{\npublic:\n std::shared_ptr<{namespace}::I{cls}Response> response;\n std::shared_ptr<{namespace}::I{cls}Indication> indication;\n'
    for method, args in req:
        params = []
        names = []
        for arg in args:
            arg = re.sub(r'^in\s+', '', arg)
            typ, name = arg.rsplit(' ', 1)
            params.append(cpp_type(typ)+' '+name)
            names.append(name)
        text += f' ScopedAStatus {method}({", ".join(params)}) override {{\n'
        if method == 'setResponseFunctions':
            text += f'  response={names[0]}; indication={names[1]};\n'
            if part == 'modem':
                text += '  if (indication) { indication->rilConnected(radio::RadioIndicationType::UNSOLICITED); indication->radioStateChanged(radio::RadioIndicationType::UNSOLICITED, backend.state()); }\n'
        elif method == 'responseAcknowledgement':
            pass
        else:
            reply = 'hangupConnectionResponse' if method == 'hangup' else method+'Response'
            assert reply in resp, (part, method)
            extras = ['{}']*(len(resp[reply])-1)
            # The actual implementations are kept separately from generated boilerplate.
            custom = custom_methods.get((part, method))
            if custom:
                text += custom+'\n'
            else:
                text += f'  if (response) response->{reply}(info(serial, radio::RadioError::REQUEST_NOT_SUPPORTED)'+''.join(', '+x for x in extras)+');\n'
        text += '  return ScopedAStatus::ok();\n }\n'
    text += '};\n'
    instance = 'default' if part == 'config' else 'slot1'
    xml += f' <hal format="aidl"><name>android.hardware.radio.{part}</name><version>4</version><fqname>I{cls}/{instance}</fqname></hal>\n'
    libs.append('android.hardware.radio.'+part+'-V4-ndk')
text += '''int main() {
 android::base::InitLogging(nullptr, android::base::LogdLogger(android::base::RADIO));
 sigset_t signals;
 sigemptyset(&signals);
 sigaddset(&signals,SIGTERM);
 sigaddset(&signals,SIGINT);
 CHECK_EQ(pthread_sigmask(SIG_BLOCK,&signals,nullptr),0);
 if (!backend.openPort()) return 1;
 ABinderProcess_setThreadPoolMaxThreadCount(1);
 ABinderProcess_startThreadPool();
'''
for part in parts:
    cls = 'Radio'+part.capitalize()
    instance = 'default' if part == 'config' else 'slot1'
    text += f' auto {part}=ndk::SharedRefBase::make<{cls}>();\n CHECK_EQ(AServiceManager_addService({part}->asBinder().get(), (std::string({cls}::descriptor)+"/{instance}").c_str()), STATUS_OK);\n'
text += ''' int signal;
 CHECK_EQ(sigwait(&signals,&signal),0);
 qmi.closePort();
 _exit(0);
}
'''
write(out/'service.cpp', text)
write(out/'radio.xml', xml+'</manifest>\n')
write(out/'Android.bp', '''cc_binary {
 name: "android.hardware.radio-service.osprey",
 vendor: true,
 relative_install_path: "hw",
 srcs: ["service.cpp"],
 cflags: ["-Wall", "-Werror", "-Wno-unused-parameter"],
 init_rc: ["radio.rc"],
 vintf_fragments: ["radio.xml"],
 shared_libs: '''+str(libs).replace("'", '"')+''',
 overrides: ["rild"],
}
''')
write(out/'radio.rc', '''service vendor.osprey-radio /vendor/bin/hw/android.hardware.radio-service.osprey
    class late_start
    user root
    group radio root
    seclabel u:r:init:s0
    disabled

on property:init.svc.osprey-modem=running
    start vendor.osprey-radio

''')
print(out)
