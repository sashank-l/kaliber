"""
TTS service — converts AI question text to audio bytes via ElevenLabs.
Falls back to AWS Polly if ElevenLabs key is not configured.
"""
import boto3
from app.config import settings

# ── ElevenLabs ──────────────────────────────────────────────────────────────

def text_to_speech_elevenlabs(text: str, voice_id: str = "EXAVITQu4vr4xnSDxMaL") -> bytes:
    """ElevenLabs TTS — returns MP3 bytes."""
    import httpx
    response = httpx.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        headers={
            "xi-api-key": settings.elevenlabs_api_key,
            "Content-Type": "application/json",
        },
        json={
            "text": text,
            "model_id": "eleven_turbo_v2",
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.8},
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.content


# ── AWS Polly fallback ───────────────────────────────────────────────────────

def text_to_speech_polly(text: str, voice: str = "Joanna") -> bytes:
    """AWS Polly TTS — returns MP3 bytes."""
    polly = boto3.client(
        "polly",
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
        region_name=settings.aws_region,
    )
    resp = polly.synthesize_speech(
        Text=text,
        OutputFormat="mp3",
        VoiceId=voice,
        Engine="neural",
    )
    return resp["AudioStream"].read()


def synthesize(text: str) -> bytes:
    """Pick TTS provider based on available keys."""
    if settings.elevenlabs_api_key:
        return text_to_speech_elevenlabs(text)
    return text_to_speech_polly(text)
