"""Шаги 2-6 и повышенные задания."""
import os, random, statistics, subprocess, threading, time
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from pymongo import MongoClient, TEXT, WriteConcern
from pymongo.errors import PyMongoError, WriteError

client = MongoClient(os.environ["MONGO_URI"])
db = client.notes
col = db.notes
col.drop(); db.notes_emb.drop(); db.notes_ref.drop(); db.comments.drop()

def ms(fn, n=20):
    t = []
    for _ in range(n):
        s = time.perf_counter(); fn(); t.append((time.perf_counter() - s) * 1000)
    return statistics.median(t)

print("== Шаг 2")
random.seed(1); now = datetime.now(timezone.utc); tags = ["python", "сети", "базы", "devops", "ai"]
s = time.perf_counter()
for b in range(100):
    col.insert_many([{"title": f"Заметка {b*1000+i}", "body": "текст про " + random.choice(tags),
        "tags": random.sample(tags, random.randint(1, 2)),
        "created_at": now - timedelta(seconds=random.randint(0, 360 * 86400))} for i in range(1000)])
print(f"вставлено {col.count_documents({})} за {time.perf_counter()-s:.1f} с")

print("== Шаг 3")
def plan(label):
    e = col.find({"tags": "сети"}).explain()["executionStats"]
    print(f"{label}: просмотрено {e['totalDocsExamined']}, найдено {e['nReturned']}, {e['executionTimeMillis']} мс")
    e = col.find({"title": "Заметка 50000"}).explain()["executionStats"]
    print(f"{label} (по title): просмотрено {e['totalDocsExamined']}, найдено {e['nReturned']}, {e['executionTimeMillis']} мс")
plan("без индекса")
col.create_index("tags"); col.create_index("title")
col.create_index([("title", TEXT), ("body", TEXT)])
col.create_index("created_at", expireAfterSeconds=60 * 60 * 24 * 365)
plan("с индексом")
print("$text 'сети':", col.count_documents({"$text": {"$search": "сети"}}))

print("== Шаг 4")
for row in col.aggregate([{"$unwind": "$tags"}, {"$group": {"_id": "$tags", "cnt": {"$sum": 1}}},
                          {"$sort": {"cnt": -1}}, {"$limit": 5}]):
    print(row)

print("== Шаг 5 (10 000 комментариев)")
comments = [{"user": f"u{i}", "text": "комментарий " * 5} for i in range(10000)]
emb = db.notes_emb.insert_one({"title": "emb", "comments": comments}).inserted_id
ref = db.notes_ref.insert_one({"title": "ref"}).inserted_id
db.comments.insert_many([dict(c, note_id=ref) for c in comments]); db.comments.create_index("note_id")
print(f"встраивание: чтение {ms(lambda: db.notes_emb.find_one({'_id': emb})):.2f} мс, "
      f"добавление {ms(lambda: db.notes_emb.update_one({'_id': emb}, {'$push': {'comments': {'user': 'x', 'text': 'y'}}})):.2f} мс")
print(f"ссылки:      чтение {ms(lambda: (db.notes_ref.find_one({'_id': ref}), list(db.comments.find({'note_id': ref})))):.2f} мс, "
      f"добавление {ms(lambda: db.comments.insert_one({'note_id': ref, 'user': 'x', 'text': 'y'})):.2f} мс")

print("== (а) $jsonSchema")
db.strict.drop()
db.create_collection("strict", validator={"$jsonSchema": {"bsonType": "object", "required": ["title", "created_at"],
    "properties": {"title": {"bsonType": "string"}, "created_at": {"bsonType": "date"}}}})
db.strict.insert_one({"title": "ok", "created_at": now}); print("корректный документ принят")
try:
    db.strict.insert_one({"created_at": now})
except WriteError as e:
    print("без title отклонён:", e.code, e.details["errmsg"])

print("== (б) курсорная пагинация")
col.create_index([("created_at", -1), ("_id", -1)])
def page(after=None, size=20):
    q = {} if not after else {"$or": [{"created_at": {"$lt": after[0]}},
                                      {"created_at": after[0], "_id": {"$lt": after[1]}}]}
    d = list(col.find(q).sort([("created_at", -1), ("_id", -1)]).limit(size))
    return d, ((d[-1]["created_at"], d[-1]["_id"]) if d else None)
p1, c1 = page(); p2, _ = page(c1)
print("страницы пересекаются:", bool({d['_id'] for d in p1} & {d['_id'] for d in p2}))
deep = list(col.find().sort([("created_at", -1), ("_id", -1)]).skip(89999).limit(1))[0]
cur = (deep["created_at"], deep["_id"])
print(f"страница №4501: skip {ms(lambda: list(col.find().sort([('created_at',-1),('_id',-1)]).skip(90000).limit(20))):.2f} мс, "
      f"курсор {ms(lambda: page(cur)):.2f} мс")

print("== Шаг 6")
time.sleep(1)
print("primary:", client.primary, " secondaries:", sorted(client.secondaries))
col.with_options(write_concern=WriteConcern("majority", wtimeout=5000)).insert_one({"title": "majority", "created_at": now})
print("запись с w=majority подтверждена")
old = client.primary
start = time.time()
try:
    client.admin.command("replSetStepDown", 30)
except PyMongoError as e:
    print("stepDown:", type(e).__name__)
col.with_options(write_concern=WriteConcern("majority", wtimeout=5000)).insert_one({"title": "after", "created_at": now})
print(f"новый primary: {client.primary}; запись прошла через {time.time()-start:.1f} с после stepDown (старый {old})")
