"""Миграция заметок из PostgreSQL в MongoDB. Повторный запуск не создаёт дублей."""
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from pymongo import MongoClient, ReplaceOne

pg = psycopg2.connect(host=os.environ["DB_HOST"], port=os.environ.get("DB_PORT", 5432),
                      dbname=os.environ["DB_NAME"], user=os.environ["DB_USER"],
                      password=os.environ["DB_PASSWORD"], sslmode=os.environ.get("DB_SSLMODE", "require"))
col = MongoClient(os.environ["MONGO_URI"]).notes.from_pg
total = 0
with pg, pg.cursor(name="migrate", cursor_factory=RealDictCursor) as cur:
    cur.execute("SELECT id, user_id, title, body, tags, created_at FROM notes")
    while rows := cur.fetchmany(5000):
        ops = []
        for r in rows:
            doc = dict(r, tags=[str(t) for t in (r["tags"] or [])])
            doc["_id"] = doc.pop("id")
            ops.append(ReplaceOne({"_id": doc["_id"]}, doc, upsert=True))
        col.bulk_write(ops, ordered=False)
        total += len(ops)
pg.close()
print("перенесено:", total, " документов в MongoDB:", col.count_documents({}))
print("пример:", col.find_one({"_id": 1}, {"_id": 1, "title": 1, "tags": 1}))
