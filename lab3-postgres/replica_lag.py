"""Запись на основной узел и ожидание появления строки на реплике."""
import os, time, statistics, psycopg2
kw = dict(host="localhost", dbname="notes", user="app", password=os.environ["DB_PASSWORD"], sslmode="require")
m, r = psycopg2.connect(port=5432, **kw), psycopg2.connect(port=5433, **kw)
m.autocommit = r.autocommit = True
lags = []
for i in range(200):
    cm, cr = m.cursor(), r.cursor()
    cm.execute("INSERT INTO notes (title) VALUES ('lag') RETURNING id"); nid = cm.fetchone()[0]
    t = time.perf_counter()
    while True:
        cr.execute("SELECT 1 FROM notes WHERE id=%s", (nid,))
        if cr.fetchone(): break
    lags.append((time.perf_counter() - t) * 1000)
print(f"200 измерений: медиана {statistics.median(lags):.2f} мс, p95 {sorted(lags)[189]:.2f} мс, макс {max(lags):.2f} мс")
