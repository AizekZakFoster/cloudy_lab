"""Демонстрация SQL-инъекции."""
from db import get_conn

user_input = "' OR '1'='1"
with get_conn() as conn, conn.cursor() as cur:
    q = f"SELECT title FROM notes WHERE title = '{user_input}'"
    cur.execute(q)
    print("запрос:", q)
    print("уязвимый вариант вернул строк:", len(cur.fetchall()))
    cur.execute("SELECT title FROM notes WHERE title = %s", (user_input,))
    print("параметризованный вернул строк:", len(cur.fetchall()))
