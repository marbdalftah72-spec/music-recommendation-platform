"""Input validation helpers for dict-shaped (API/JSON) payloads."""
from __future__ import annotations

from typing import Any

from .errors import ValidationError

TRACK_REQUIRED = ("id", "title", "artist")
USER_REQUIRED = ("id", "name")


def _check_required(data: Any, required, kind: str) -> dict:
    if not isinstance(data, dict):
        raise ValidationError(f"{kind} payload must be an object/dict")
    missing = [k for k in required if not str(data.get(k, "")).strip()]
    if missing:
        raise ValidationError(f"{kind} payload missing required fields: {', '.join(missing)}")
    return data


def validate_track_dict(data: Any) -> dict:
    data = _check_required(data, TRACK_REQUIRED, "track")
    for key in ("energy", "danceability", "valence", "acousticness", "popularity"):
        if key in data and not 0 <= float(data[key]) <= 1:
            raise ValidationError(f"{key} must be between 0 and 1")
    if "duration_sec" in data and float(data["duration_sec"]) <= 0:
        raise ValidationError("duration_sec must be positive")
    if "tags" in data and not isinstance(data["tags"], list):
        raise ValidationError("tags must be a list")
    return data


def validate_user_dict(data: Any) -> dict:
    return _check_required(data, USER_REQUIRED, "user")


def validate_rating(score: Any) -> float:
    try:
        value = float(score)
    except (TypeError, ValueError):
        raise ValidationError("rating must be a number")
    if not 1.0 <= value <= 5.0:
        raise ValidationError("rating must be between 1 and 5")
    return value


def validate_limit(limit: Any, maximum: int = 100) -> int:
    try:
        value = int(limit)
    except (TypeError, ValueError):
        raise ValidationError("limit must be an integer")
    if value <= 0:
        raise ValidationError("limit must be positive")
    return min(value, maximum)


def sanitize_text(text: Any, max_length: int = 500) -> str:
    cleaned = " ".join(str(text or "").split())
    return cleaned[:max_length]
