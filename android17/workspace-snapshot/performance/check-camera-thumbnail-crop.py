from io import BytesIO
from pathlib import Path

from PIL import ExifTags, Image, ImageChops, ImageStat

root = Path(__file__).resolve().parent
for name in ['115547', '115554', '115559']:
    image = Image.open(root / f'photo-thumbnail-{name}.jpg')
    image.load()
    assert image.size == (4152, 3120)
    info = image.getexif().get_ifd(ExifTags.IFD.IFD1)
    tiff = image.info['exif'][6:]
    thumbnail = Image.open(BytesIO(tiff[info[513]:info[513] + info[514]]))
    thumbnail.load()
    assert thumbnail.size == (160, 90)
    width = image.width
    height = int(width * thumbnail.height / thumbnail.width) & ~1
    if height > image.height:
        height = image.height
        width = int(height * thumbnail.width / thumbnail.height) & ~1
    x = ((image.width - width) // 2) & ~1
    y = ((image.height - height) // 2) & ~1
    crop = image.crop((x, y, x + width, y + height))
    references = [im.resize(thumbnail.size, Image.Resampling.BILINEAR).convert('L')
                  for im in [crop, image]]
    errors = [ImageStat.Stat(ImageChops.difference(ref, thumbnail.convert('L'))).mean[0]
              for ref in references]
    assert errors[0] < errors[1] * 0.8, errors
    print(name, 'cropped/stretched MAE:', errors)

focus = (root / 'camera-af-full-range.log').read_text()
assert focus.count('Osprey focus position 511 contrast') >= 2
assert focus.count('Osprey focus selected') >= 2
assert 'libcamera: ERROR' not in focus
