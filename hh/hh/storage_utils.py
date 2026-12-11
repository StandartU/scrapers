import os

import boto3
from dotenv import load_dotenv

load_dotenv()

AWS_ACCESS_KEY_ID=os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY=os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_BUCKET_NAME=os.getenv("AWS_BUCKET_NAME")

session = boto3.Session(
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name="ru-central1"
)

s3 = session.client(service_name="s3", endpoint_url="https://storage.yandexcloud.net")


def upload_file(local_path: str, s3_path: str) -> None:
    with open(local_path, "rb") as f:
        s3.upload_fileobj(f, AWS_BUCKET_NAME, s3_path)


def get_presigned_url(file_name: str, expires_days: int = 14) -> str:
    expires_in = expires_days * 24 * 60 * 60
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": AWS_BUCKET_NAME, "Key": file_name},
        ExpiresIn=expires_in
    )
