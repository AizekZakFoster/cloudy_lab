"""Заметки с вложениями: метаданные в PostgreSQL, файлы в объектном хранилище (S3)."""
import json
import logging
import os
import time
import uuid
from contextlib import contextmanager

import boto3
import psycopg2
from flask import Flask, jsonify, request
from psycopg2.extras import RealDictCursor
from werkzeug.utils import secure_filename

logging.basicConfig(level=logging.INFO, format='%(message)s')
log = logging.getLogger('notes')
app = Flask(__name__)


def jlog(**fields):
    log.info(json.dumps(fields, ensure_ascii=False))


@app.before_request
def _start_timer():
    request.environ['t0'] = time.perf_counter()


@app.after_request
def _access_log(resp):
    if request.path not in ('/health', '/ready'):
        jlog(event='request', method=request.method, path=request.path, status=resp.status_code,
             ms=round((time.perf_counter() - request.environ.get('t0', time.perf_counter())) * 1000, 1))
    return resp


def _connect():
    kwargs = dict(
        host=os.environ.get('DB_HOST', 'db'), port=os.environ.get('DB_PORT', '5432'),
        dbname=os.environ.get('DB_NAME', 'notes'), user=os.environ.get('DB_USER', 'app'),
        password=os.environ['DB_PASSWORD'], sslmode=os.environ.get('DB_SSLMODE', 'require'),
        connect_timeout=2)
    if os.environ.get('DB_TARGET_SESSION_ATTRS'):     # при нескольких узлах выбираем основной
        kwargs['target_session_attrs'] = os.environ['DB_TARGET_SESSION_ATTRS']
    return psycopg2.connect(**kwargs)


@contextmanager
def get_conn():
    """Соединение с повторными попытками (экспоненциальная пауза), закрывается после использования."""
    attempts = int(os.environ.get('DB_RETRIES', '4'))
    for attempt in range(attempts):
        try:
            conn = _connect()
            break
        except psycopg2.OperationalError as exc:
            jlog(event='db_connect_retry', attempt=attempt + 1, error=str(exc).strip()[:120])
            if attempt == attempts - 1:
                raise
            time.sleep(min(0.3 * 2 ** attempt, 2))
    try:
        with conn:
            yield conn
    finally:
        conn.close()


_s3 = None


def get_s3():
    global _s3
    if _s3 is None:
        _s3 = boto3.client('s3', endpoint_url=os.environ.get('S3_ENDPOINT'),
                           aws_access_key_id=os.environ['S3_KEY'],
                           aws_secret_access_key=os.environ['S3_SECRET'],
                           region_name=os.environ.get('S3_REGION', 'us-east-1'))
    return _s3


def bucket():
    return os.environ['S3_BUCKET']


@app.get('/health')
def health():
    """Liveness: процесс жив. БД не проверяем, чтобы её сбой не вызывал перезапуски."""
    return jsonify(status='ok', version=os.environ.get('APP_VERSION', '1'),
                   commit=os.environ.get('COMMIT_SHA', 'dev'))


@app.get('/ready')
def ready():
    """Readiness: Pod получает трафик, только если доступна БД."""
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute('SELECT 1')
        return jsonify(status='ready')
    except Exception:
        return jsonify(status='db unavailable'), 503


@app.get('/notes')
def list_notes():
    with get_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute('SELECT id, title, body FROM notes ORDER BY id DESC LIMIT 50')
        return jsonify(cur.fetchall())


@app.post('/notes')
def add_note():
    data = request.get_json(silent=True) or {}
    if not data.get('title'):
        return jsonify(error='title is required'), 400
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute('INSERT INTO notes (title, body) VALUES (%s, %s) RETURNING id',
                    (data['title'], data.get('body', '')))
        return jsonify(id=cur.fetchone()[0]), 201


@app.post('/notes/<int:note_id>/attachments')
def attach(note_id):
    f = request.files.get('file')
    if f is None:
        return jsonify(error='file is required'), 400
    key = f'notes/{note_id}/{uuid.uuid4()}-{secure_filename(f.filename)}'
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute('SELECT 1 FROM notes WHERE id = %s', (note_id,))
        if cur.fetchone() is None:
            return jsonify(error='note not found'), 404
        get_s3().upload_fileobj(f, bucket(), key)
        cur.execute('INSERT INTO attachments (note_id, s3_key) VALUES (%s, %s) RETURNING id',
                    (note_id, key))
        return jsonify(id=cur.fetchone()[0], key=key), 201


@app.get('/attachments/<int:att_id>/url')
def attachment_url(att_id):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute('SELECT s3_key FROM attachments WHERE id = %s', (att_id,))
        row = cur.fetchone()
    if row is None:
        return jsonify(error='not found'), 404
    url = get_s3().generate_presigned_url('get_object', Params={'Bucket': bucket(), 'Key': row[0]},
                                          ExpiresIn=300)
    return jsonify(url=url)
