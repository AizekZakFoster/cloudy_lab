#!/usr/bin/env bash
# Учебный аналог объектного хранилища: бакет с версионированием и пользователь с правами только на этот бакет.
set -euo pipefail
: "${MINIO_ROOT_PASSWORD:?задайте MINIO_ROOT_PASSWORD в окружении}"
export PATH=$PATH:/opt/mm/bin; BKT=notes-final-files
pidof minio >/dev/null || (MINIO_ROOT_USER=admin MINIO_ROOT_PASSWORD="$MINIO_ROOT_PASSWORD" setsid /opt/mm/bin/minio server /var/tmp/minio-data --address :9000 >/tmp/minio.log 2>&1 &)
for i in $(seq 30); do curl -sf localhost:9000/minio/health/live >/dev/null && break; sleep 1; done
mc alias set local http://localhost:9000 admin "$MINIO_ROOT_PASSWORD" >/dev/null
mc mb --ignore-existing local/$BKT >/dev/null; mc version enable local/$BKT >/dev/null
cat > /tmp/notes-policy.json <<JSON
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":["s3:GetObject","s3:PutObject","s3:ListBucket"],
"Resource":["arn:aws:s3:::$BKT","arn:aws:s3:::$BKT/*"]}]}
JSON
S=$(head -c 18 /dev/urandom | base64 | tr -d '/+=')
mc admin policy create local notes-app-only /tmp/notes-policy.json >/dev/null 2>&1 || true
mc admin user rm local notes-app >/dev/null 2>&1 || true
mc admin user add local notes-app "$S" >/dev/null; mc admin policy attach local notes-app-only --user notes-app >/dev/null
echo -n "$S" > /var/tmp/minio-notes-app.secret; echo "бакет $BKT (версионирование включено), пользователь notes-app с минимальными правами"
