#!/usr/bin/env bash
# Ежедневная полная копия (cron: 0 3 * * * /opt/lab/pg_backup.sh); WAL архивируется непрерывно. Хранятся 3 последние копии.
set -euo pipefail
W=${W:-/var/tmp/pgha}; B=/usr/lib/postgresql/16/bin; D=$W/backups/$(date +%Y%m%d-%H%M%S)
su postgres -c "$B/pg_basebackup -c fast -h /tmp -D $D"
ls -1d $W/backups/* | sort | head -n -3 | xargs -r rm -rf
echo "копия: $D"
