"""(в) Выборка 1000 заметок: PostgreSQL и MongoDB (одни и те же данные, постоянные соединения)."""
import os, statistics, time, psycopg2
from pymongo import MongoClient
pg = psycopg2.connect(host=os.environ["DB_HOST"], dbname="notes", user="app",
                      password=os.environ["DB_PASSWORD"], sslmode="require")
col = MongoClient(os.environ["MONGO_URI"]).notes.from_pg
def a():
    with pg.cursor() as c:
        c.execute("SELECT id,title,body,tags,created_at FROM notes ORDER BY id LIMIT 1000"); c.fetchall()
def b():
    list(col.find().sort("_id", 1).limit(1000))
for name, fn in (("PostgreSQL", a), ("MongoDB", b)):
    fn(); t = []
    for _ in range(50):
        s = time.perf_counter(); fn(); t.append((time.perf_counter() - s) * 1000)
    print(f"{name}: медиана {statistics.median(t):.2f} мс (50 повторов)")
