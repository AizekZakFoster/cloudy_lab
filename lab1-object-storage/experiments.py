"""Проверки доступа, версионирования, lifecycle и повышенные задания."""
import json, os, tempfile, time, urllib.request, urllib.error
from boto3.s3.transfer import TransferConfig
from storage import *

def code(url):
    try:
        return urllib.request.urlopen(url).status
    except urllib.error.HTTPError as e:
        return e.code

plain = f"{os.environ['S3_ENDPOINT']}/{BUCKET}/images/photo.jpg"
print("== 3a. Доступ")
print("обычная ссылка:", code(plain))
u = presigned_url("images/photo.jpg", 5)
print("подписанная ссылка (5 с):", code(u))
time.sleep(7)
print("та же ссылка через 7 с:", code(u))

print("== 4. Версионирование")
s3.put_bucket_versioning(Bucket=BUCKET, VersioningConfiguration={"Status": "Enabled"})
for text in (b"version one", b"version two"):
    s3.put_object(Bucket=BUCKET, Key="notes.txt", Body=text)
def versions():
    r = s3.list_object_versions(Bucket=BUCKET, Prefix="notes.txt")
    for v in r.get("Versions", []):
        print("  версия", v["VersionId"], "latest =", v["IsLatest"])
    for m in r.get("DeleteMarkers", []):
        print("  маркер удаления", m["VersionId"], "latest =", m["IsLatest"])
    return r
versions()
delete("notes.txt")
print("после delete_object:")
r = versions()
s3.delete_object(Bucket=BUCKET, Key="notes.txt", VersionId=r["DeleteMarkers"][0]["VersionId"])
print("маркер удалён, содержимое:", s3.get_object(Bucket=BUCKET, Key="notes.txt")["Body"].read().decode())
old = r["Versions"][-1]["VersionId"]
body = s3.get_object(Bucket=BUCKET, Key="notes.txt", VersionId=old)["Body"].read()
s3.put_object(Bucket=BUCKET, Key="notes.txt", Body=body)
print("восстановлена первая версия:", s3.get_object(Bucket=BUCKET, Key="notes.txt")["Body"].read().decode())

print("== 5. Lifecycle")
s3.put_bucket_lifecycle_configuration(Bucket=BUCKET, LifecycleConfiguration={"Rules": [
    {"ID": "tmp-cleanup", "Status": "Enabled", "Filter": {"Prefix": "tmp/"}, "Expiration": {"Days": 1}}]})
print(s3.get_bucket_lifecycle_configuration(Bucket=BUCKET)["Rules"])

print("== Базовые: 10 файлов в docs/")
for i in range(1, 11):
    s3.put_object(Bucket=BUCKET, Key=f"docs/file{i:02}.txt", Body=b"x" * (i * 1000))
print("файлов:", len(list_keys("docs/")), " суммарный размер, байт:", total_size("docs/"))
download("docs/file01.txt", "/tmp/file01.txt"); print("download:", os.path.getsize("/tmp/file01.txt"), "байт")
delete("docs/file01.txt"); print("после delete файлов:", len(list_keys("docs/")))

print("== (а) Политика: public/ читается анонимно")
s3.put_object(Bucket=BUCKET, Key="public/hello.txt", Body=b"hello")
s3.put_bucket_policy(Bucket=BUCKET, Policy=json.dumps({"Version": "2012-10-17", "Statement": [{
    "Effect": "Allow", "Principal": {"AWS": ["*"]}, "Action": ["s3:GetObject"],
    "Resource": [f"arn:aws:s3:::{BUCKET}/public/*"]}]}))
base = f"{os.environ['S3_ENDPOINT']}/{BUCKET}"
print("public/hello.txt:", code(base + "/public/hello.txt"))
print("docs/file02.txt:", code(base + "/docs/file02.txt"))

print("== (б) Серверное шифрование")
s3.put_object(Bucket=BUCKET, Key="secret.txt", Body=b"top secret", ServerSideEncryption="AES256")
print("head_object ServerSideEncryption =", s3.head_object(Bucket=BUCKET, Key="secret.txt").get("ServerSideEncryption"))

print("== (в) Multipart, 200 МБ")
big = "/tmp/big.bin"
with open(big, "wb") as f:
    for _ in range(200):
        f.write(os.urandom(1 << 20))
single = TransferConfig(multipart_threshold=1 << 30, use_threads=False)
multi = TransferConfig(multipart_threshold=8 << 20, multipart_chunksize=16 << 20, max_concurrency=8)
for name, cfg in (("обычная", single), ("multipart", multi)):
    times = []
    for i in range(3):
        t = time.perf_counter(); s3.upload_file(big, BUCKET, "big.bin", Config=cfg); times.append(time.perf_counter() - t)
    print(f"{name}: " + ", ".join(f"{x:.2f}" for x in times) + f" с; среднее {sum(times)/3:.2f} с")
    print("  ETag:", s3.head_object(Bucket=BUCKET, Key="big.bin")["ETag"])
for v in s3.list_object_versions(Bucket=BUCKET, Prefix="big.bin").get("Versions", []):
    s3.delete_object(Bucket=BUCKET, Key="big.bin", VersionId=v["VersionId"])
os.remove(big)
