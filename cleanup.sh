#!/usr/bin/env bash
# Удаление всех ресурсов учебного стенда после защиты (локальный аналог «удалите кластер, БД, диски, бакеты»).
set -u
kubectl delete namespace notes-final notes notes-helm --ignore-not-found --wait=false
docker rm -f k3s-agent1 k3s-agent2 2>/dev/null
pkill -x k3s-server; pkill -x registry; pkill -x minio; pkill -x mongod
su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D /var/tmp/pgha/primary -m fast stop" 2>/dev/null
su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D /var/tmp/pgha/replica -m fast stop" 2>/dev/null
rm -rf /var/tmp/pgha /var/tmp/minio-data /var/tmp/agents /var/tmp/registry /var/lib/rancher /etc/rancher
docker system prune -af --volumes >/dev/null 2>&1
echo "ресурсы удалены"
