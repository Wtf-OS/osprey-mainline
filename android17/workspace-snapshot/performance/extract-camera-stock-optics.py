from pathlib import Path
import hashlib,json,struct,math
perf=Path(__file__).resolve().parent
vendor=perf.parents[1]/'vendor/motorola/osprey/proprietary/vendor/lib'
known=[('s5k3m2',0x9674,'3ac7762907d9ed4f0f26b835eefe286e816e93b3111ff47523c73a0c40ca75a4',3.64,2.0),('s5k5e2',0x6f5c,'c333f487747cad324bb6c84752597009a628e842f0b8300ea380955ad72f590e',2.471,2.2)]
result={}
for model,libaddr,expected,focal,aperture in known:
 p=vendor/('libmmcamera_'+model+'.so');b=p.read_bytes()
 assert hashlib.sha256(b).hexdigest()==expected,model
 assert b[:7]==b'\x7fELF\x01\x01\x01' and struct.unpack_from('<H',b,18)[0]==40
 phoff=struct.unpack_from('<I',b,28)[0];ents,n=struct.unpack_from('<HH',b,42)
 assert ents==32 and phoff+n*ents<=len(b)
 segments=[struct.unpack_from('<8I',b,phoff+i*ents) for i in range(n)]
 def read(addr,size):
  for typ,off,va,pa,fs,ms,flags,align in segments:
   if typ==1 and va<=addr and addr+size<=va+fs:
    assert off+addr-va+size<=len(b)
    return b[off+addr-va:off+addr-va+size]
  raise ValueError(hex(addr))
 if model=='s5k3m2':
  assert read(0x1bc4,6)==bytes.fromhex('0c 48 a5 42 78 44')
  returned=0x1bcc+struct.unpack('<I',read(0x1bf8,4))[0]
 else:
  assert read(0x1b20,6)==bytes.fromhex('01 48 78 44 70 47')
  returned=0x1b26+struct.unpack('<I',read(0x1b28,4))[0]
 assert returned==libaddr,'Entry point does not return the pinned sensor_lib address'
 ptr=struct.unpack('<I',read(libaddr+0x34,4))[0]
 values=struct.unpack('<6f',read(ptr,24))
 assert math.isclose(values[0],focal,abs_tol=1e-6) and math.isclose(values[2],aperture,abs_tol=1e-6)
 assert math.isclose(values[1],1.12,abs_tol=1e-6)
 result[model]={'blob':str(p.relative_to(perf.parents[1])),'sha256':expected,'sensor_lib_address':hex(libaddr),'lens_pointer_offset':'0x34','lens_address':hex(ptr),'focal_length_mm':focal,'f_number':aperture,'raw_float_values':values}
(perf/'camera-stock-optics.json').write_text(json.dumps(result,indent=2))
print('Both stock lens records match pinned ARM32 blobs:',[(m,r['focal_length_mm'],r['f_number']) for m,r in result.items()])
