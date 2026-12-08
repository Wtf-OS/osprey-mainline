from io import BytesIO
from pathlib import Path

from PIL import ExifTags, Image, ImageChops, ImageStat

root = Path(__file__).resolve().parent
rear = ['photo-hal-jpeg-stride.jpg', 'photo-jpeg-114623.jpg',
        'photo-jpeg-114631.jpg', 'photo-jpeg-114742.jpg']
front = ['photo-jpeg-114822.jpg', 'photo-jpeg-114824.jpg', 'photo-jpeg-114827.jpg']
for name in rear + front:
    image = Image.open(root / name)
    image.load()
    assert image.size == ((4152, 3120) if name in rear else (2552, 1920)), name
    exif = image.getexif()
    assert exif.get(274) in range(1, 9), name
    info = exif.get_ifd(ExifTags.IFD.IFD1)
    assert 513 in info and 514 in info, name
    tiff = image.info['exif'][6:]
    thumbnail = Image.open(BytesIO(tiff[info[513]:info[513] + info[514]]))
    thumbnail.load()
    reference = image.resize(thumbnail.size, Image.Resampling.NEAREST).convert('L')
    difference = ImageStat.Stat(ImageChops.difference(reference, thumbnail.convert('L'))).mean[0]
    assert difference < 25, (name, difference)
    print(name, image.size, 'thumbnail MAE', round(difference, 2))

zoom = (root / 'camera-hal-jpeg-zoom.log').read_text()
assert 'Photo rendered crop=(1556, 1170)/1038x780' in zoom
assert 'Sent repeating Preview request, zoom = 4,00' in zoom
print('Both sensors, EXIF thumbnails and rear 4x JPEG crop verified.')
