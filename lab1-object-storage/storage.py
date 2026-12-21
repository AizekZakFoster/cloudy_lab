"""Лабораторная 1: работа с S3-совместимым хранилищем через boto3."""
import os
import boto3

s3 = boto3.client(
    "s3",
    endpoint_url=os.environ["S3_ENDPOINT"],
    aws_access_key_id=os.environ["S3_KEY"],
    aws_secret_access_key=os.environ["S3_SECRET"],
    region_name=os.environ.get("S3_REGION", "us-east-1"),
)
BUCKET = os.environ["S3_BUCKET"]


def upload(path, key, content_type="application/octet-stream"):
    s3.upload_file(path, BUCKET, key, ExtraArgs={"ContentType": content_type})


def download(key, path):
    s3.download_file(BUCKET, key, path)


def delete(key):
    s3.delete_object(Bucket=BUCKET, Key=key)


def list_keys(prefix=""):
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix)
    return [o["Key"] for p in pages for o in p.get("Contents", [])]


def total_size(prefix=""):
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix)
    return sum(o["Size"] for p in pages for o in p.get("Contents", []))


def presigned_url(key, seconds=300):
    return s3.generate_presigned_url(
        "get_object", Params={"Bucket": BUCKET, "Key": key}, ExpiresIn=seconds)


if __name__ == "__main__":
    upload("photo.jpg", "images/photo.jpg", "image/jpeg")
    print(list_keys("images/"))
    print(presigned_url("images/photo.jpg"))
