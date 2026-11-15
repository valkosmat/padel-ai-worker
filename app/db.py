import psycopg

from .config import Settings


class Database:
    def __init__(self, settings: Settings) -> None:
        self._conninfo = settings.database_url

    def ping(self) -> None:
        with psycopg.connect(self._conninfo, connect_timeout=2) as conn:
            conn.execute("SELECT 1")

    def insert_clip(self, video_id: int, s3_key: str, start: int, end: int) -> None:
        with psycopg.connect(self._conninfo) as conn:
            conn.execute(
                "INSERT INTO video_clips (parent_video_id, s3_key, start_time_seconds, end_time_seconds) "
                "VALUES (%s, %s, %s, %s)",
                (video_id, s3_key, start, end),
            )

    def set_status(self, video_id: int, status: str) -> None:
        with psycopg.connect(self._conninfo) as conn:
            conn.execute("UPDATE videos SET status = %s WHERE id = %s", (status, video_id))
