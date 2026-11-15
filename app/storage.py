import boto3
from botocore.config import Config

from .config import Settings


class Storage:
    def __init__(self, settings: Settings) -> None:
        client_config = Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            retries={"max_attempts": 3, "mode": "standard"},
        )
        self._bucket = settings.minio_bucket
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.minio_endpoint,
            aws_access_key_id=settings.minio_access_key,
            aws_secret_access_key=settings.minio_secret_key,
            region_name="us-east-1",
            config=client_config,
        )

    def healthcheck(self) -> None:
        self._client.head_bucket(Bucket=self._bucket)

    def download(self, key: str, dest_path: str) -> None:
        self._client.download_file(self._bucket, key, dest_path)

    def upload(self, local_path: str, key: str, content_type: str = "video/mp4") -> None:
        self._client.upload_file(
            local_path,
            self._bucket,
            key,
            ExtraArgs={"ContentType": content_type},
        )
