#!/usr/bin/env bash
# Часть A на loop-устройствах (локальный вариант без облака). Запуск от root.
W=/var/tmp/lab2; mkdir -p $W /data /restore; cd $W
S=$(cd - >/dev/null; pwd)
run(){ echo "\$ $*"; eval "$@" 2>&1; }
run "dd if=/dev/zero of=disk.img bs=1M count=700 status=none"
D=$(losetup -fP --show disk.img); run "lsblk $D"
run "$SCRIPTS/mount_data.sh $D /data"
run "$SCRIPTS/mount_data.sh $D /data"
run "df -h /data"; run "blkid $D"; run "grep /data /etc/fstab"
run "umount /data && mount -a && df -h /data"
run "dd if=/dev/zero of=/data/test.bin bs=1M count=512 oflag=direct"
run "rm /data/test.bin"
run "fio --name=rand --directory=/data --rw=randrw --bs=4k --size=256m --runtime=30 --time_based --ioengine=libaio --iodepth=16 --direct=1 | grep -E 'read:|write:| bw|lat .*avg'"
run "rm /data/rand.0.0"
run "echo 'важные данные' > /data/important.txt && sync"
run "fsfreeze -f /data && cp --sparse=always disk.img snap.img; fsfreeze -u /data"
run "rm /data/important.txt && ls /data"
run "cp --sparse=always snap.img restore.img"
R=$(losetup -fP --show restore.img)
run "mount -o nouuid $R /restore 2>/dev/null || mount $R /restore"; run "cat /restore/important.txt"
run "umount /restore"; losetup -d $R
run "truncate -s 1000M disk.img && losetup -c $D && resize2fs $D && df -h /data"
run "umount /data"; losetup -d $D; sed -i '\# /data #d' /etc/fstab
run "for i in 1 2 3 4 5 6 7 8 9; do $SCRIPTS/snapshot_rotate.sh snap.img snaps; done; ls snaps | wc -l"
rm -rf snaps snap.img restore.img disk.img
