#!/usr/bin/env bash
# Идемпотентно форматирует диск (только если на нём нет ФС) и монтирует его.
# Использование: sudo ./mount_data.sh /dev/vdb /data
set -euo pipefail
DEV=${1:?укажите устройство}
MNT=${2:-/data}
[ -b "$DEV" ] || { echo "$DEV не является блочным устройством" >&2; exit 1; }

FS=$(blkid -p -o value -s TYPE "$DEV" || true)
PT=$(blkid -p -o value -s PTTYPE "$DEV" || true)
if [ -n "$PT" ]; then
    echo "на $DEV есть таблица разделов ($PT), не форматирую" >&2; exit 1
fi
if [ -z "$FS" ]; then
    echo "ФС не найдена, создаю ext4 на $DEV"; mkfs.ext4 -q "$DEV"; FS=ext4
else
    echo "на $DEV уже есть $FS, форматирование пропущено"
fi
UUID=$(blkid -s UUID -o value "$DEV")
mkdir -p "$MNT"
grep -q "UUID=$UUID " /etc/fstab || echo "UUID=$UUID $MNT $FS defaults,nofail 0 2" >> /etc/fstab
if mountpoint -q "$MNT"; then echo "$MNT уже смонтирован"; else mount "$MNT"; echo "смонтировано в $MNT"; fi
