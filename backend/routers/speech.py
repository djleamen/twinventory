from fastapi import APIRouter, UploadFile

from services.elevenlabs_client import transcribe_audio
from utils import check_upload_size

router = APIRouter(prefix="/speech", tags=["speech"])

# A spoken search query is a few seconds of audio; cap what gets forwarded to
# ElevenLabs.
MAX_AUDIO_BYTES = 10 * 1024 * 1024


@router.post("/transcribe")
async def transcribe_route(audio: UploadFile) -> dict[str, str]:
    audio_bytes = check_upload_size(await audio.read(MAX_AUDIO_BYTES + 1), MAX_AUDIO_BYTES, "audio")
    filename = audio.filename or "recording.webm"
    content_type = audio.content_type or "audio/webm"
    return {"text": transcribe_audio(audio_bytes, filename, content_type)}
