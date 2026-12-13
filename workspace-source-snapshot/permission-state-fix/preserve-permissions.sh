#!/sbin/sh
set -eu

dir=/data/misc/apexdata/com.android.permission
primary=$dir/access.abx
reserve=$dir/access.abx.reservecopy

for file in "$primary" "$reserve"; do
    [ -f "$file" ] || { echo "Missing $file"; exit 1; }
    [ ! -e "$file.corrupt-20260927" ] || { echo "Backup exists for $file"; exit 1; }
    magic=$(od -An -tx1 -N4 "$file" | tr -d ' \n')
    [ "$magic" = 00000000 ] || { echo "Unexpected header in $file: $magic"; exit 1; }
done

mv "$primary" "$primary.corrupt-20260927"
mv "$reserve" "$reserve.corrupt-20260927"
sync
echo "Preserved both zeroed permission files"
