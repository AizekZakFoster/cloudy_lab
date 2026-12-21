"""Запись раз в 200 мс с повторами (экспоненциальная пауза). Измеряет простой при failover."""
import os, time, psycopg2

DSN = dict(host="localhost,localhost", port="5432,5433", dbname="notes", user="app",
           password=os.environ["DB_PASSWORD"], sslmode="require",
           target_session_attrs="read-write", connect_timeout=2)

def write():
    c = psycopg2.connect(**DSN)
    try:
        with c, c.cursor() as cur:
            cur.execute("INSERT INTO notes (title) VALUES ('ping')")
    finally:
        c.close()

start, down, delay, attempts = time.time(), None, 0.2, 0
while time.time() - start < 25:
    try:
        write()
        if down:
            print(f"восстановлено: простой {time.time()-down:.1f} с, неудачных попыток {attempts}")
            down, attempts = None, 0
        delay = 0.2
    except psycopg2.OperationalError:
        if not down:
            down = time.time(); print("соединение потеряно")
        attempts += 1
        delay = min(delay * 2, 3)
    time.sleep(delay)
