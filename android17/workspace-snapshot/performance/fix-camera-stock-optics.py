from pathlib import Path
import difflib
perf=Path(__file__).resolve().parent;root=Path('/home/debian/osprey-port/libcamera-osprey')
changes={}
def change(rel, replacements):
 p=root/rel;s=p.read_text();old=s
 for a,b in replacements:
  assert s.count(a)==1,(rel,a,s.count(a));s=s.replace(a,b)
 (perf/(p.stem+'-before-stock-optics'+p.suffix)).write_text(old)
 changes[rel]=(old,s)
change('src/android/camera_capabilities.cpp',[
 ('\t/* Lens static metadata. */\n', '\t/* Lens static metadata. */\n\tfloat lensAperture = 2.53 / 100;\n\tfloat lensFocalLength = 1.0;\n\tconst auto sensorModel = properties.get(properties::Model);\n\t// Optics from the osprey stock sensor libraries\' default_lens_info records.\n\tif (sensorModel == "s5k3m2") {\n\t\tlensAperture = 2.0;\n\t\tlensFocalLength = 3.64;\n\t} else if (sensorModel == "s5k5e2") {\n\t\tlensAperture = 2.2;\n\t\tlensFocalLength = 2.471;\n\t}\n'),
 ('\tstd::vector<float> lensApertures = {\n\t\t2.53 / 100,\n\t};','\tstd::vector<float> lensApertures = { lensAperture };'),
 ('\tstd::vector<float> lensFocalLengths = {\n\t\t1,\n\t};','\tstd::vector<float> lensFocalLengths = { lensFocalLength };'),
 ('\t\tANDROID_LENS_APERTURE,\n\t\tANDROID_LENS_OPTICAL_STABILIZATION_MODE,', '\t\tANDROID_LENS_APERTURE,\n\t\tANDROID_LENS_FOCAL_LENGTH,\n\t\tANDROID_LENS_OPTICAL_STABILIZATION_MODE,'),
 ('\tfloat lensAperture = 2.53 / 100;\n\trequestTemplate->addEntry(ANDROID_LENS_APERTURE, lensAperture);', '\tif (staticMetadata_->getEntry(ANDROID_LENS_INFO_AVAILABLE_APERTURES, &entry) && entry.count)\n\t\trequestTemplate->addEntry(ANDROID_LENS_APERTURE, entry.data.f, 1);\n\tif (staticMetadata_->getEntry(ANDROID_LENS_INFO_AVAILABLE_FOCAL_LENGTHS, &entry) && entry.count)\n\t\trequestTemplate->addEntry(ANDROID_LENS_FOCAL_LENGTH, entry.data.f, 1);')])
change('src/android/camera_device.cpp',[
 ('\tif (settings.getEntry(ANDROID_LENS_APERTURE, &entry))\n\t\tresultMetadata->addEntry(ANDROID_LENS_APERTURE, entry.data.f, 1);\n\n\tfloat focal_length = 1.0;\n\tresultMetadata->addEntry(ANDROID_LENS_FOCAL_LENGTH, focal_length);','\t// Both osprey lenses have fixed optics: report capabilities, not requested values.\n\tif (capabilities_.staticMetadata()->getEntry(ANDROID_LENS_INFO_AVAILABLE_APERTURES, &entry) && entry.count)\n\t\tresultMetadata->addEntry(ANDROID_LENS_APERTURE, entry.data.f, 1);\n\tif (capabilities_.staticMetadata()->getEntry(ANDROID_LENS_INFO_AVAILABLE_FOCAL_LENGTHS, &entry) && entry.count)\n\t\tresultMetadata->addEntry(ANDROID_LENS_FOCAL_LENGTH, entry.data.f, 1);')])
change('src/android/jpeg/post_processor_jpeg.cpp',[
 ('ret = requestMetadata.getEntry(ANDROID_LENS_APERTURE, &entry);','ret = resultMetadata->getEntry(ANDROID_LENS_APERTURE, &entry);'),
 ('\texif.setFocalLength(1.0);', '\tif (resultMetadata->getEntry(ANDROID_LENS_FOCAL_LENGTH, &entry) && entry.count)\n\t\texif.setFocalLength(*entry.data.f);')])
for rel,(old,new) in changes.items(): (root/rel).write_text(new)
(perf/'camera-stock-optics.patch').write_text(''.join(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel)) for rel,(a,b) in changes.items()))
print('Stock optics connected across capabilities, defaults, fixed results and EXIF')
