"""저장소에서 사용하는 변경 불가능한 모델."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Commit:
    """부모 hash를 포함한 변경 불가능한 커밋 기록."""

    hash: str
    message: str
    author: str
    timestamp: datetime
    parents: tuple[str, ...]
