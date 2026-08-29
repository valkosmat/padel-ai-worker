import boto3
from botocore.config import Config

client = boto3.client(
    "s3",
    endpoint_url="http://minio:9000",
    aws_access_key_id="minioadmin",
    aws_secret_access_key="minioadmin123",
    region_name="us-east-1",
    config=Config(s3={"addressing_style": "path"}, signature_version="s3v4"),
)

objects = client.list_objects_v2(Bucket="padel-video-bucket").get("Contents", [])
for obj in objects:
    print(obj["Key"], obj["Size"])
