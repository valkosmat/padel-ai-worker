from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    kafka_broker: str = "kafka:9092"
    kafka_topic: str = "video-processing"
    kafka_group_id: str = "ai-worker"
    kafka_poll_timeout_sec: float = 1.0

    minio_endpoint: str = "http://minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin123"
    minio_bucket: str = "padel-video-bucket"

    database_url: str = "postgresql://padel_user:padel_password@postgres-db:5432/padel_db"

    sample_fps: float = 2.0
    min_clip_seconds: float = 3.0
    max_clip_seconds: float = 120.0
    garbage_max_seconds: float = 3.0
    pre_roll_seconds: float = 1.0
    post_roll_seconds: float = 1.0
    black_frame_threshold: float = 0.9
    scene_shift_threshold: float = 0.5
    max_static_mad: float = 2.0
    boundary_merge_seconds: float = 1.0
    frame_height_analysis: int = 90
    tmp_dir: str = "/tmp/ai-worker"

    # ML segmentation
    use_ml_segmentation: bool = False
    ml_player_model: str = "yolov8n.pt"
    ml_imgsz: int = 640
    ml_conf: float = 0.25
    ml_track_fps: float = 5.0
    ml_device: str | None = None
    court_homography_path: str | None = None
    court_homography_json: str | None = None


settings = Settings()
