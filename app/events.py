import dataclasses
from typing import Any


@dataclasses.dataclass(frozen=True)
class VideoReadyEvent:
    video_id: int
    s3_key: str
    owner_id: int

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "VideoReadyEvent":
        return cls(
            video_id=int(payload["video_id"]),
            s3_key=str(payload["s3_key"]),
            owner_id=int(payload["owner_id"]),
        )
