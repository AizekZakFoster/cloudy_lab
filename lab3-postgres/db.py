"""Доступ к PostgreSQL. Все значения передаются параметрами."""
import os
from contextlib import contextmanager
import psycopg2
from psycopg2.extras import RealDictCursor


@contextmanager
def get_conn():
    conn = psycopg2.connect(
        host=os.environ["DB_HOST"], port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ["DB_NAME"], user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"], sslmode=os.environ.get("DB_SSLMODE", "require"),
        connect_timeout=3)
    try:
        with conn:          # commit / rollback
            yield conn
    finally:
        conn.close()        # with conn сам соединение не закрывает


def add_note(title, body, tags, user_id=None):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO notes (title, body, tags, user_id) VALUES (%s,%s,%s,%s) RETURNING id",
                    (title, body, tags, user_id))
        return cur.fetchone()[0]


def list_notes(limit=20):
    with get_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT id, title, created_at FROM notes ORDER BY created_at DESC LIMIT %s", (limit,))
        return cur.fetchall()


def get_note(note_id):
    with get_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM notes WHERE id = %s", (note_id,))
        return cur.fetchone()


def update_note(note_id, title=None, body=None, tags=None):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("UPDATE notes SET title=COALESCE(%s,title), body=COALESCE(%s,body), "
                    "tags=COALESCE(%s,tags) WHERE id=%s", (title, body, tags, note_id))
        return cur.rowcount == 1


def delete_note(note_id):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s", (note_id,))
        return cur.rowcount == 1


if __name__ == "__main__":
    nid = add_note("Из Python", "Работает", ["python"], 1)
    print("add:", nid)
    print("update:", update_note(nid, body="Обновлено"))
    print("get:", get_note(nid)["body"])
    print("list:", [r["title"] for r in list_notes()])
    print("delete:", delete_note(nid), "-> get:", get_note(nid))
