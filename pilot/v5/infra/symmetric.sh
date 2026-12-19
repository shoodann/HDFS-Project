#!/bin/bash
set -euo pipefail
base=/home/hdfslab/hdfs-lab
modprobe dm-delay
if pgrep -u hdfslab -x java >/dev/null; then echo "Stop Hadoop before migration"; exit 1; fi
for i in {1..5}; do
 dir=$base/$i/data
 img=/var/tmp/hdfs-pilot-dn$i.img
 name=hdfs_pilot_dn$i
 if mountpoint -q "$dir"; then continue; fi
 if [[ $i != 5 && ! -e $img ]]; then
  test ! -e "$dir.v4"
  test -d "$dir/current"
  mv "$dir" "$dir.v4"
  mkdir "$dir"
  fallocate -l 2G "$img"
  new=yes
 else new=no; fi
 test -f "$img"
 test -z "$(ls -A "$dir")"
 dev=$(losetup -j "$img" | cut -d: -f1)
 if [[ -z $dev ]]; then dev=$(losetup --find --show "$img"); fi
 sectors=$(blockdev --getsz "$dev")
 if [[ ! -b /dev/mapper/$name ]]; then dmsetup create "$name" --table "0 $sectors delay $dev 0 0 $dev 0 0"; fi
 if [[ $new == yes ]]; then mkfs.ext4 -q "/dev/mapper/$name"; fi
 mount "/dev/mapper/$name" "$dir"
 if [[ $new == yes ]]; then
  cp -a "$dir.v4/." "$dir/"
  diff -qr "$dir.v4/current" "$dir/current"
 fi
 chown hdfslab:hdfslab "$dir"
done
for i in {1..5}; do
 echo "DN$i"
 findmnt -n -o SOURCE,FSTYPE,OPTIONS "$base/$i/data"
 dmsetup table hdfs_pilot_dn$i
done
