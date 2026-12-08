#!/system/bin/sh
set -eu
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_054438.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_055025.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_055734.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_060113.mp4'"
content delete --uri content://media/external/video/media --where "_data='/storage/emulated/0/Movies/VID_20261014_060504.mp4'"
