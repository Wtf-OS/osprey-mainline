#!/system/bin/sh
set -eu
content delete --uri content://media/external/images/media --where "_data='/storage/emulated/0/Pictures/IMG_20261014_064114.jpg'"
content delete --uri content://media/external/images/media --where "_data='/storage/emulated/0/Pictures/IMG_20261014_064129.jpg'"
content delete --uri content://media/external/images/media --where "_data='/storage/emulated/0/Pictures/IMG_20261014_064816.jpg'"
