#!/bin/bash
set -eu
# Only the loop device created here may be formatted.
name=hdfs_pilot_dn5
dir=/home/hdfslab/hdfs-lab/5/data
img=/var/tmp/hdfs-pilot-dn5.img
case "$1" in
 init|mount)
 mkdir -p "$dir"
 test -z "$(ls -A "$dir")"
 if [[ $1 == mount && -b /dev/mapper/$name ]]; then
  mount "/dev/mapper/$name" "$dir"
  exit
 fi
 if [[ $1 == init ]]; then
  test ! -e "$img"
  fallocate -l 2G "$img"
 else
  test -f "$img"
  test -z "$(losetup -j "$img")"
 fi
 dev=$(losetup --find --show "$img")
 sectors=$(blockdev --getsz "$dev")
 dmsetup create "$name" --table "0 $sectors delay $dev 0 0 $dev 0 0"
 if [[ $1 == init ]]; then mkfs.ext4 -q "/dev/mapper/$name"; fi
 mount "/dev/mapper/$name" "$dir"
 chown hdfslab:hdfslab "$dir"
 ;;
 0|4|10)
 mountpoint -q "$dir"
 dev=$(losetup -j "$img" | cut -d: -f1)
 test -b "$dev"
 sectors=$(blockdev --getsz "$dev")
 dmsetup reload "$name" --table "0 $sectors delay $dev 0 $1 $dev 0 0"
 dmsetup resume "$name"
 dmsetup table "$name"
 ;;
 *) exit 2;;
esac
