from pathlib import Path
p=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/check-camera-inplace-luma.py');s=p.read_text();a="header += 'struct { Size size; } outputCfg{window_};\\nif(!old) {\\n'+allocation+'\\n}\\n'";assert s.count(a)==1
b="helper_begin=new.index('static void smoothLumaRow(')\nhelper_end=new.index('\\n\\n}',helper_begin)+3\nhelper=new[helper_begin:helper_end]\nheader=header.replace('namespace controls::draft',helper+'\\nnamespace controls::draft',1)\n"
s=s.replace(a,b+a);p.write_text(s)
