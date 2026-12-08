from pathlib import Path
import subprocess,shutil
base=Path('/home/debian/osprey-port');root=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');cpp=root/'src/libcamera/software_isp/debayer_cpu.cpp';hdr=root/'src/libcamera/software_isp/debayer_cpu.h';s=cpp.read_text();h=hdr.read_text()
a='\ttemplate<bool addAlphaByte, bool ccmEnabled>\n\tvoid debayer10P_BGBG_BGR888';assert h.count(a)==1
h=h.replace(a,'#if defined(__ARM_NEON)\n\ttemplate<bool addAlphaByte, bool ccmEnabled, unsigned int pattern>\n\tint debayer10PNeon(uint8_t *&dst, const uint8_t *src[]);\n#endif\n\n'+a)
helper=(perf/'raw10-neon-helper.txt').read_text().replace('New::raw10Neon','DebayerCpu::debayer10PNeon');helper=helper.replace(' const int bytes=',' static_assert(pattern < 4);\n const int bytes=')
formatter=shutil.which('clang-format')
for candidate in [base/'lineage/prebuilts/clang-tools/linux-x86/bin/clang-format',base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/clang-format']:
 if candidate.exists():formatter=str(candidate);break
if formatter:helper=subprocess.check_output([formatter,'--style=file','--assume-filename='+str(cpp)],input=helper.encode()).decode()
else:helper='\n'.join(('\t'*((len(l)-len(l.lstrip(' '))))+l.lstrip(' ')) if l.startswith(' ') else l for l in helper.splitlines())+'\n'
anchor='template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer10P_BGBG';assert s.count(anchor)==1;s=s.replace(anchor,'#if defined(__ARM_NEON)\n'+helper+'#endif\n\n'+anchor)
for pattern,name in enumerate(['BGBG','GRGR','GBGB','RGRG']):
 a=s.index('void DebayerCpu::debayer10P_'+name);b=s.index('\n}\n',a)+2;body=s[a:b];old='for (int x = 0; x < widthInBytes;)';assert body.count(old)==1
 body=body.replace(old,'int x = 0;\n#if defined(__ARM_NEON)\n\tx = debayer10PNeon<addAlphaByte, ccmEnabled, '+str(pattern)+'>(dst, src);\n#endif\n\tfor (; x < widthInBytes;)');s=s[:a]+body+s[b:]
(perf/'debayer-before-raw10-neon.cpp').write_text(cpp.read_text());(perf/'debayer-before-raw10-neon.h').write_text(hdr.read_text());cpp.write_text(s);hdr.write_text(h)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
