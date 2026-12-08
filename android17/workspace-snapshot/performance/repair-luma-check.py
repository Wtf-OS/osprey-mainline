from pathlib import Path
p=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/check-camera-inplace-luma.py');s=p.read_text();s=s.replace("helper_end=new.index('\\n\\n}',helper_begin)+3","helper_end=new.index('\\n}\\n',helper_begin)+2");p.write_text(s)
