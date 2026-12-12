import base64
import mimetypes
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import HTTPException

load_dotenv(Path(__file__).parent / ".env")

UPLOADS_DIR = Path(__file__).parent / "uploads"


def _get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def resolve_image_url(image_url: str) -> str:
    """External APIs can't reach our local /static uploads, so inline them as data URIs."""
    if not image_url.startswith("/static/"):
        return image_url
    path = UPLOADS_DIR / Path(image_url).name
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def check_upload_size(data: bytes, limit: int, kind: str) -> bytes:
    """Reject an empty upload or one over ``limit`` bytes.

    Callers read ``limit + 1`` bytes, so a too-large upload is detected
    without reading all of it into memory.
    """
    if not data:
        raise HTTPException(status_code=400, detail=f"No {kind} received.")
    if len(data) > limit:
        raise HTTPException(
            status_code=413,
            detail=f"The {kind} is larger than {limit // (1024 * 1024)} MB.",
        )
    return data
