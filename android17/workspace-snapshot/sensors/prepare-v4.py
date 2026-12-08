from pathlib import Path
import hashlib,json,shutil,struct,zlib,subprocess
p=Path(__file__).parent;r=Path('/home/debian/osprey-port');tree=r/'lineage';common=tree/'device/motorola/msm8916-common'
sha=lambda data:hashlib.sha256(data).hexdigest()
base=(p/'boot-sensors-v3.img').read_bytes();assert sha(base)=='90b67c01e9cadd04ba99527f5047f5eb5c95a20ef6ebe5bfc735b15d408ae786'
offset=512*1024;size=struct.unpack_from('<I',base,offset+8)[0];page=struct.unpack_from('<I',base,offset+36)[0]
assert struct.unpack_from('<I',base,offset+16)[0]==0
old=base[offset+page:offset+page+size];gz=zlib.decompressobj(31);gz.decompress(old);dtb=gz.unused_data
assert dtb[:4]==b'\xd0\x0d\xfe\xed'
(p/'before-suspend.dtb').write_bytes(dtb)
subprocess.run(['dtc','-q','-I','dts','-O','dtb','-o',str(p/'compass.dtbo'),str(p/'compass-overlay.dts')],check=True)
subprocess.run(['fdtoverlay','-i',str(p/'before-suspend.dtb'),'-o',str(p/'compass.dtb'),str(p/'compass.dtbo')],check=True)
config=(r/'mainline-a16-out/.config').read_text();assert 'CONFIG_SUSPEND=y\n' in config and 'CONFIG_PM_SLEEP=y\n' in config
kernel=(r/'mainline-a16-out/arch/arm64/boot/Image.gz').read_bytes()+(p/'compass.dtb').read_bytes()
boot=bytearray(base[:offset+page]);struct.pack_into('<I',boot,offset+8,len(kernel));boot+=kernel;assert len(boot)<=len(base);boot+=bytes(len(base)-len(boot))
boot[offset+576:offset+608]=hashlib.sha1(kernel+struct.pack('<I',len(kernel))+bytes(8)).digest()+bytes(12)
(p/'boot-sensors-v4.img').write_bytes(boot)
modules=common/'mainline-boot/modules';shutil.copy2(r/'mainline-a16-out/drivers/iio/magnetometer/ak8975.ko',modules/'ak8975.ko')
release=(r/'mainline-a16-out/include/config/kernel.release').read_text().strip();digests={}
for module in sorted(modules.glob('*.ko')):
    if module.name=='stml0xx-accel.ko':source=p/module.name
    elif module.name=='osprey-camera-id.ko':source=r/'osprey-camera-id-a16-build'/module.name
    else:
        matches=list((r/'mainline-a16-out').rglob(module.name));assert len(matches)==1,(module.name,matches);source=matches[0]
    data=source.read_bytes();assert b'vermagic='+release.encode()+b' ' in data,module.name
    if source!=module:shutil.copy2(source,module)
    digests[module.name]=sha(data)
helper=common/'mainline-boot/osprey-hardware.sh';s=helper.read_text()
if '\nload ak8975\n' not in s:s+='\nload ak8975\n'
helper.write_text(s)
receipt={'base_boot_sha256':sha(base),'boot_sha256':sha(boot),'module_sha256':digests['stml0xx-accel.ko'],'modules':digests,'kernel_release':release,'change':'Enable suspend and AK09912 compass; preserve lk2nd and existing DT configuration'}
(p/'manifest.json').write_text(json.dumps(receipt,indent=2)+'\n')
f=p/'prepare-install.py';s=f.read_text().replace('boot-sensors-v3.img','boot-sensors-v4.img').replace('osprey-a17-navigation-sensors-v3.zip','osprey-a17-navigation-sensors-v4.zip')
needle='for target, source in sources.items():'
if "sources.setdefault('system/vendor/lib/modules/'" not in s:s=s.replace(needle,"for module in (common/'mainline-boot/modules').glob('*.ko'):\n    sources.setdefault('system/vendor/lib/modules/'+module.name, module)\n"+needle)
f.write_text(s)
f=p.parent/'package.py';s=f.read_text().replace("boot-sensors-v3.img","boot-sensors-v4.img")
if "fix['modules'].update(sensors_manifest" not in s:s=s.replace("fix['modules']['stml0xx-accel.ko'] = sensors_manifest['module_sha256']", "fix['modules'].update(sensors_manifest['modules'])")
f.write_text(s)
print('prepared boot and',len(digests),'matching modules')
