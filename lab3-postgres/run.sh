#!/usr/bin/env bash
# Локальный стенд: основной узел 5432, реплика 5433, PITR-копия 5434.
B=/usr/lib/postgresql/16/bin; W=/var/tmp/pg; SRC=$(cd "$(dirname "$0")"; pwd)
export DB_HOST=localhost DB_PORT=5432 DB_NAME=notes DB_USER=app DB_SSLMODE=require
pg(){ su postgres -c "$*"; }
run(){ echo "\$ $*"; eval "$@" 2>&1; }
PSQL(){ PGPASSWORD=$DB_PASSWORD psql "host=localhost port=${P:-5432} dbname=notes user=app sslmode=require" "$@" 2>&1; }
PART=${1:-1}
if [ $PART = 1 ]; then
rm -rf $W; mkdir -p $W/wal; cp $SRC/*.py $SRC/schema.sql $W/; chown -R postgres $W; cd $W
head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n' > $W/.pw
export DB_PASSWORD=$(cat $W/.pw)
pg_ctlcluster 16 main stop 2>/dev/null
pg "$B/initdb --auth-host=scram-sha-256 -E UTF8 --locale=C.UTF-8 -D $W/main" >/dev/null 2>&1
cat >> main/postgresql.conf <<CONF
port = 5432
wal_level = replica
archive_mode = on
archive_command = 'cp %p $W/wal/%f'
ssl = on
ssl_cert_file = '/etc/ssl/certs/ssl-cert-snakeoil.pem'
ssl_key_file = '/etc/ssl/private/ssl-cert-snakeoil.key'
unix_socket_directories = '/tmp'
CONF
pg "$B/pg_ctl -D $W/main -l $W/main.log -w start" >/dev/null
pg "psql -h /tmp -c \"CREATE ROLE app LOGIN PASSWORD '$DB_PASSWORD'\" -c 'CREATE DATABASE notes OWNER app'" >/dev/null
export DB_PASSWORD=$(cat $W/.pw)
echo "## Шаг 1"; PSQL -c '\conninfo' -f schema.sql -c 'SELECT id,title,tags FROM notes'
echo "## Шаг 2"; run "python3 db.py"; run "python3 injection.py"
echo "## Шаг 3"
PSQL -c "INSERT INTO notes (title, body) SELECT 'Заметка ' || g, md5(g::text) FROM generate_series(1,200000) g" -c 'ANALYZE notes'
Q="EXPLAIN ANALYZE SELECT * FROM notes WHERE title = 'Заметка 150000'"
echo "-- без индекса"; PSQL -c "$Q"; PSQL -c 'CREATE INDEX idx_notes_title ON notes (title)'; echo "-- с индексом"; PSQL -c "$Q"
echo "## Шаг 4 (PITR)"
pg "$B/pg_basebackup -c fast -h /tmp -D $W/base"
run "PSQL -c 'SELECT count(*) FROM notes'"
sleep 1; T=$(pg "psql -h /tmp -d notes -Atc 'select now()'"); echo "точка восстановления: $T"; sleep 1
run "PSQL -c 'DELETE FROM notes WHERE id > 100' -c 'SELECT count(*) FROM notes'"
pg "psql -h /tmp -c 'select pg_switch_wal()'" >/dev/null; sleep 3
pg "cp -a $W/base $W/pitr"
cat >> pitr/postgresql.conf <<CONF
port = 5434
archive_mode = off
restore_command = 'cp $W/wal/%f %p'
recovery_target_time = '$T'
recovery_target_action = 'promote'
CONF
touch pitr/recovery.signal; chown postgres pitr/recovery.signal
pg "$B/pg_ctl -D $W/pitr -l $W/pitr.log -w start" >/dev/null; sleep 3
echo "восстановленный (новый) кластер, порт 5434:"; P=5434 PSQL -c 'SELECT count(*) FROM notes'
echo "исходный кластер:"; PSQL -c 'SELECT count(*) FROM notes'
pg "$B/pg_ctl -D $W/pitr -w stop" >/dev/null; rm -rf pitr base
# возвращаем удалённые строки для следующих шагов
PSQL -c "INSERT INTO notes (title, body) SELECT 'Заметка ' || g, md5(g::text) FROM generate_series(1,200000) g" >/dev/null
else
cd $W; export DB_PASSWORD=$(cat $W/.pw)
echo "## Шаг 5 (pgbench)"
export PGPASSWORD=$DB_PASSWORD PGSSLMODE=require
$B/pgbench -i -q -s 10 -h localhost -U app notes 2>&1 | tail -1
for c in 10 50; do run "$B/pgbench -c $c -j 2 -T 60 -h localhost -U app notes | grep -E 'clients|latency average|tps|processed'"; done
unset PGPASSWORD
echo "## (а) реплика"
pg "$B/pg_basebackup -c fast -h /tmp -D $W/replica -R"; echo "port = 5433" >> replica/postgresql.conf
pg "$B/pg_ctl -D $W/replica -l $W/replica.log -w start" >/dev/null; sleep 2
run "python3 replica_lag.py"
echo "## (в) только чтение"
pg "psql -h /tmp -d notes -c \"CREATE ROLE reader LOGIN PASSWORD '$DB_PASSWORD'\" -c 'GRANT SELECT ON notes, users TO reader'"
export PGPASSWORD=$DB_PASSWORD
run "psql 'host=localhost dbname=notes user=reader' -c 'SELECT count(*) FROM users' -c \"INSERT INTO users(name,email) VALUES ('x','x@x')\""
unset PGPASSWORD
echo "## (б) failover"
python3 -u failover.py > failover.log 2>&1 & F=$!
sleep 5; echo "остановка основного узла"; pg "$B/pg_ctl -D $W/main -m immediate stop" >/dev/null
sleep 5; echo "повышение реплики (pg_ctl promote), через 5 с после отказа"; pg "$B/pg_ctl -D $W/replica promote" >/dev/null
wait $F; cat failover.log
pg "$B/pg_ctl -D $W/replica -w stop" >/dev/null
fi
