"""Match the input surface buffer count to the Venus encoder pipeline."""
from pathlib import Path
import subprocess

root = Path.home() / 'osprey-port/lineage'
components = root / 'external/v4l2_codec2/components'
plugin = root / 'frameworks/av/media/codec2/sfplugin'

def replace(path, before, after):
    text = path.read_text()
    if (after and after in text) or (not after and before not in text):
        return
    assert text.count(before) == 1, path
    path.write_text(text.replace(before, after))

replace(components / 'EncodeInterface.cpp',
        '''    addParameter(DefineParam(mRequestedPipelineDelay, C2_PARAMKEY_PIPELINE_DELAY_REQUEST)
                         .withDefault(new C2RequestedPipelineDelayTuning(UINT32_MAX))
                         .withFields({C2F(mRequestedPipelineDelay, value).any()})
                         .withSetter(Setter<decltype(*mRequestedPipelineDelay)>::StrictValueWithNoDeps)
                         .build());

''', '')
replace(components / 'include/v4l2_codec2/components/EncodeInterface.h',
        '    std::shared_ptr<C2RequestedPipelineDelayTuning> mRequestedPipelineDelay;\n', '')

replace(plugin / 'C2NodeImpl.cpp',
        '''    std::shared_ptr<Codec2Client::Component> comp = mComp.lock();
    C2RequestedPipelineDelayTuning requestedDelay(UINT32_MAX);
    const bool lowLatency = comp &&
            comp->query({&requestedDelay}, {}, C2_DONT_BLOCK, nullptr) == C2_OK &&
            requestedDelay && requestedDelay.value <= 1;
    if (lowLatency || mWidth * mHeight > 4096 * 2340) {''',
        '''    std::shared_ptr<Codec2Client::Component> comp = mComp.lock();
    if (comp && comp->getName() == "c2.v4l2.avc.encoder") {
        // The V4L2 encoder has two input blocks. Keep two more slots for the producer.
        params->bufferCountActual = 4;
        ALOGD("V4L2 AVC input surface uses %d buffers", params->bufferCountActual);
    } else if (mWidth * mHeight > 4096 * 2340) {''')

helper = Path(__file__).with_name('build-fix.py')
recipe = helper.read_text().split('\nhelper =', 1)[1]
recipe = 'helper =' + recipe
recipe = recipe[:recipe.index('if sys.argv')] + recipe[recipe.index("recipe = recipe.replace('graph.write_text"):]
recipe = recipe.replace('libv4l2_codec2_components', 'libsfplugin_ccodec')
recipe = recipe.replace('scrcpy-codec2-scoped', 'scrcpy-queue-scoped')
recipe = recipe.replace('external/v4l2_codec2/components/', 'frameworks/av/media/codec2/sfplugin/')
recipe = recipe.replace('android_vendor_arm_armv8-a_cortex-a53_shared',
                        'android_arm_armv8-a_cortex-a53_shared_cfi')
exec(compile(recipe, str(helper), 'exec'), globals())

# The V4L2 factory allocates EncodeInterface and must agree with its new size.
for part, graph in (('components', 'scrcpy-codec2'), ('v4l2', 'scrcpy-layout')):
    name = f'libv4l2_codec2_{part}'
    output = (f'out/soong/.intermediates/external/v4l2_codec2/{part}/{name}/'
              f'android_vendor_arm_armv8-a_cortex-a53_shared/{name}.so')
    subprocess.run(['prebuilts/build-tools/linux-x86/bin/ninja',
                    '-f', str(root.parent / f'{graph}-scoped/recipes.ninja'),
                    '-j4', output], cwd=root, check=True)
