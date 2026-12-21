import os

import psycopg2
from flask import Flask, jsonify, request
from psycopg2.extras import RealDictCursor

app = Flask(__name__)


def get_conn():
    return psycopg2.connect(
        host=os.environ.get('DB_HOST', 'db'),
        port=os.environ.get('DB_PORT', '5432'),
        dbname=os.environ.get('DB_NAME', 'notes'),
        user=os.environ.get('DB_USER', 'app'),
        password=os.environ.get('DB_PASSWORD', 'secret'),
        sslmode=os.environ.get('DB_SSLMODE', 'prefer'),
        connect_timeout=2,
    )


@app.get('/health')
def health():
    return jsonify(status='ok', version=os.environ.get('APP_VERSION', '1'),
                   commit=os.environ.get('COMMIT_SHA', 'dev'))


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
