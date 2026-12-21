#!/usr/bin/env bash
# Создаёт снимок-копию образа диска и оставляет 7 последних (локальный аналог снимков облака).
# cron: 0 3 * * * /opt/lab/snapshot_rotate.sh /var/lab/disk.img /var/lab/snapshots
set -euo pipefail
SRC=$1; DIR=$2; KEEP=${KEEP:-7}
mkdir -p "$DIR"
cp --sparse=always "$SRC" "$DIR/snap-$(date +%Y%m%d-%H%M%S-%N).img"
ls -1 "$DIR"/snap-*.img | sort | head -n -"$KEEP" | xargs -r rm -f
