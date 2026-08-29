import boto3
import psycopg
from botocore.config import Config

client = boto3.client(
    "s3",
    endpoint_url="http://minio:9000",
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin123",
    region_name="us-east-1",
    config=Config(s3={"addressing_style": "path"}, signature_version="s3v4"),
)

while True:
    resp = client.list_objects_v2(Bucket="padel-video-bucket")
    for obj in resp.get("Contents", []):
        client.delete_object(Bucket="padel-video-bucket", Key=obj["Key"])
        print("deleted", obj["Key"])
    if not resp.get("IsTruncated"):
        break

with psycopg.connect("postgresql://padel_user:padel_password@postgres-db:5432/padel_db") as conn:
    conn.execute("DELETE FROM users WHERE email LIKE 'e2e_%'")
    print("deleted e2e users")