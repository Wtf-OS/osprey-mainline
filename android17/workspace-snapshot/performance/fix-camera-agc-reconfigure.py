from pathlib import Path
import difflib
import subprocess

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
p = base/'libcamera-osprey/src/ipa/softisp/softisp.cpp'
before = p.read_text()
assert 'previousExposureUs' not in before
(perf/'softisp-before-agc-carry.cpp').write_text(before)
s = before.replace('#include <chrono>','#include <algorithm>\n#include <chrono>\n#include <cmath>',1)
s = s.replace('struct IPAContext context_;','struct IPAContext context_;\n\tbool configured_ = false;',1)
needle = 'int IPASoftIsp::configure(const IPAConfigInfo &configInfo, ControlInfoMap *ipaControls)\n{'
assert s.count(needle)==1
s = s.replace(needle,needle+'''
\tconst auto previousAgc = configured_ ? context_.activeState.agc : agc::ActiveState{};
\tconst double previousExposureUs = configured_ ?
\t\tcontext_.configuration.agc.lineDuration.get<std::micro>() * previousAgc.automatic.exposure : 0;
\tconfigured_ = false;
''')
needle = '\t*ipaControls = { ControlInfoMap::Map(context_.ctrlMap), controls::controls };'
assert s.count(needle)==1
s = s.replace(needle,'''\t// Keep metered exposure when switching between preview and still sensor modes.
\tauto &agc = context_.activeState.agc;
\tconst auto &session = context_.configuration.agc;
\tconst double lineUs = session.lineDuration.get<std::micro>();
\tif (previousAgc.autoExposureEnabled && previousAgc.autoGainEnabled &&
\t    agc.autoExposureEnabled && agc.autoGainEnabled && lineUs > 0 &&
\t    std::isfinite(previousExposureUs) && previousExposureUs > 0 &&
\t    std::isfinite(previousAgc.automatic.gain) && previousAgc.automatic.gain > 0) {
\t\tconst auto &range = context_.sensorControls.find(V4L2_CID_EXPOSURE)->second;
\t\tagc.automatic.exposure = static_cast<uint32_t>(std::lround(std::clamp(
\t\t\tpreviousExposureUs / lineUs,
\t\t\tdouble(range.min().get<int32_t>()), double(range.max().get<int32_t>()))));
\t\tagc.automatic.gain = std::clamp(previousAgc.automatic.gain,
\t\t\tdouble(session.minAnalogueGain), double(session.maxAnalogueGain));
\t}

\tconfigured_ = true;
''' + needle)
needle = 'int IPASoftIsp::start()\n{\n\treturn 0;\n}'
assert s.count(needle)==1
s = s.replace(needle,'''int IPASoftIsp::start()
{
\tControlList ctrls(context_.sensorControls);
\tagc::prepareControls(ctrls, context_.camHelper.get(),
\t\t\t     context_.activeState.agc.automatic.exposure,
\t\t\t     context_.activeState.agc.automatic.gain);
\tsetSensorControls.emit(ctrls);
\treturn 0;
}''')
p.write_text(s)
(perf/'camera-agc-reconfigure.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),s.splitlines(True),fromfile='a/src/ipa/softisp/softisp.cpp',tofile='b/src/ipa/softisp/softisp.cpp')))
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so','src/ipa/softisp/ipa_softisp.so'],check=True)
