#!/system/bin/sh
set -eu
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_052724.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_052826.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_053929.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_054047.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_054211.mp4'"
