#!/system/bin/sh
set -eu
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_050955.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_051214.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_051420.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_052334.mp4'"
