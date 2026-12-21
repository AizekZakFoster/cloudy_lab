"""Шаг 1: CRUD."""
import os
from datetime import datetime, timezone
from pymongo import MongoClient

client = MongoClient(os.environ["MONGO_URI"])
col = client[os.environ.get("MONGO_DB", "notes")].notes

doc = {
    "title": "Лекция по сетям", "body": "OSI и TCP/IP", "tags": ["сети", "лекция"],
    "author": {"name": "Айдар", "group": "ПИ-21"},
    "comments": [{"user": "Мария", "text": "Полезно"}],
    "created_at": datetime.now(timezone.utc),
}
note_id = col.insert_one(doc).inserted_id
print("insert:", col.find_one({"_id": note_id})["title"])
col.update_one({"_id": note_id}, {"$push": {"comments": {"user": "Иван", "text": "Спасибо"}}, "$inc": {"views": 1}})
for n in col.find({"tags": "сети"}).sort("created_at", -1).limit(10):
    print("find:", n["title"], "комментариев:", len(n.get("comments", [])), "views:", n.get("views"))
print("delete:", col.delete_one({"_id": note_id}).deleted_count)
