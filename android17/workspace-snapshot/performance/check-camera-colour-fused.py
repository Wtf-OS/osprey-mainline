from pathlib import Path
import subprocess
root=Path(__file__).resolve().parent
source=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
a=source.index('static int colourToNv12(');b=source.index('\n}\n',a)+2
p=root/'check-camera-colour-fused.cpp';code=p.read_text();a=code.index('static int colourToNv12(');b=code.index('\n}\n',a)+2;p.write_text(code[:a]+source[source.index('static int colourToNv12('):source.index('\n}\n',source.index('static int colourToNv12('))+2]+code[b:])
code=p.read_text().replace('{4152,7}}','{4152,7},{4152,3120},{2552,1920}}').replace('28 exact','36 exact');host=root/'check-camera-colour-full-host.cpp';host.write_text(code)
subprocess.run(['/usr/bin/c++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(host),'-lyuv','-o','/tmp/check-camera-colour-full-host'],check=True);subprocess.run(['/tmp/check-camera-colour-full-host'],check=True)
