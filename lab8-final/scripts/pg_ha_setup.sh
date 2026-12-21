#!/usr/bin/env bash
# Учебный аналог управляемого PostgreSQL с HA: основной узел :5432, реплика :5433, архив WAL, резервные копии.
# В облаке это один managed-кластер с репликой в другой зоне; скрипт показывает, что именно оно делает.
set -euo pipefail
B=/usr/lib/postgresql/16/bin; W=${W:-/var/tmp/pgha}
pg(){ su postgres -c "$*"; }
rm -rf $W; mkdir -p $W/wal $W/backups; chown -R postgres $W
head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n' > $W/.pw; PW=$(cat $W/.pw)
pg "$B/initdb -E UTF8 --locale=C.UTF-8 --auth-host=scram-sha-256 -D $W/primary" >/dev/null
cat >> $W/primary/postgresql.conf <<CONF
port = 5432
listen_addresses = '*'
wal_level = replica
archive_mode = on
archive_command = 'cp %p $W/wal/%f'
max_wal_senders = 5
ssl = on
ssl_cert_file = '/etc/ssl/certs/ssl-cert-snakeoil.pem'
ssl_key_file = '/etc/ssl/private/ssl-cert-snakeoil.key'
unix_socket_directories = '/tmp'
CONF
echo "host all all 0.0.0.0/0 scram-sha-256" >> $W/primary/pg_hba.conf
echo "host replication replicator 127.0.0.1/32 scram-sha-256" >> $W/primary/pg_hba.conf
pg "$B/pg_ctl -D $W/primary -l $W/primary.log -w start" >/dev/null
pg "psql -h /tmp -c \"CREATE ROLE app LOGIN PASSWORD '$PW'\" -c \"CREATE ROLE replicator REPLICATION LOGIN PASSWORD '$PW'\" -c 'CREATE DATABASE notes OWNER app'" >/dev/null
PGPASSWORD=$PW psql "host=127.0.0.1 dbname=notes user=app sslmode=require" -q -f "$(dirname "$0")/../schema.sql"
pg "PGPASSWORD=$PW $B/pg_basebackup -c fast -h 127.0.0.1 -U replicator -D $W/replica -R" 
echo "port = 5433" >> $W/replica/postgresql.conf
pg "$B/pg_ctl -D $W/replica -l $W/replica.log -w start" >/dev/null
echo "основной :5432 и реплика :5433 запущены"
