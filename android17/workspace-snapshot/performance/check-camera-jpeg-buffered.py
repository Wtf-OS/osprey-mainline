"""Check the rejected buffered-destination experiment without applying it."""
from pathlib import Path
import sys

perf = Path(__file__).resolve().parent
script = (perf / 'check-camera-jpeg-bounds.py').read_text()
manager_anchor = "manager=source[source.index('class JpegDestination'):source.index('constexpr uint8_t expandJpegLuma')]"
assert script.count(manager_anchor) == 1
script = script.replace(manager_anchor, 'manager=Path(' + repr(str(perf/'jpeg-buffered-manager.inc')) + ').read_text()')
extra = r'''
    for(size_t length:{0u,1u,4095u,4096u,4097u,8192u,8193u,65536u}) {
        for(size_t capacity:{size_t(0),length?length-1:0,length,length+1}) {
            std::vector<uint8_t> bytes(capacity+16,0x5a);
            JpegDestination destination{std::span(bytes).subspan(8,capacity)};
            jpeg_compress_struct state{};state.dest=&destination;
            destination.init_destination(&state);
            size_t done=0;
            while(length-done>=4096) {
                // libjpeg may keep its cursor locally until the callback returns.
                for(size_t i=0;i<4096;i++) destination.next_output_byte[i]=uint8_t(done+i);
                assert(destination.empty_output_buffer(&state));done+=4096;
            }
            for(size_t i=0;i<length-done;i++) destination.next_output_byte[i]=uint8_t(done+i);
            destination.free_in_buffer-=length-done;
            destination.term_destination(&state);
            assert(destination.size()==(capacity<length?-ENOSPC:int(length)));
            for(unsigned i=0;i<8;i++)assert(bytes[i]==0x5a&&bytes[capacity+8+i]==0x5a);
            if(capacity>=length)for(size_t i=0;i<length;i++)assert(bytes[i+8]==uint8_t(i));
        }
    }
    puts("Buffered destination: zero/exact/partial/multiple blocks and stale callback cursor passed");
'''
anchor = '    puts("Production JPEG bounds:'
assert script.count(anchor) == 1
script = script.replace(anchor, extra + '\n' + anchor)
script = script.replace('#include <jpeglib.h>', '#if defined(__ARM_NEON)\n#include <arm_neon.h>\n#endif\n#include <jpeglib.h>')
if '--android' in sys.argv:
    base = Path('/home/debian/osprey-port')
    compiler = base / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi35-clang++'
    script = script.replace("'/usr/bin/c++'", repr(str(compiler)))
    script = script.replace("'-fsanitize=address,undefined',", "'-static-libstdc++', '-I" + str(base/'lineage/external/libjpeg-turbo') + "', '-I" + str(base/'lineage/external/libyuv/include') + "', '-L" + str(base/'lineage/out/target/product/osprey/system/lib') + "',")
    script = script.replace("binary=Path(temp)/'check'", "binary=Path(" + repr(str(perf/'check-camera-jpeg-buffered')) + ")")
    script = script.replace('subprocess.run([str(binary)],check=True)', "print('ARM JPEG bounds check built')")
exec(compile(script, str(perf / 'check-camera-jpeg-bounds.py'), 'exec'))
