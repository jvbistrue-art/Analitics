from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

API_BASE = "https://api.elevenlabs.io/v1"
DEFAULT_DIALOGUE_MODEL = os.getenv("ELEVENLABS_DIALOGUE_MODEL", "eleven_v3")
DEFAULT_NARRATOR_MODEL = os.getenv(
    "ELEVENLABS_NARRATOR_MODEL", "eleven_multilingual_v2"
)


class ElevenLabsError(RuntimeError):
    pass


@dataclass
class VoiceMatch:
    voice_id: str
    name: str
    description: str
    preview_url: str | None = None


def _api_key() -> str:
    key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not key:
        raise ElevenLabsError(
            "ELEVENLABS_API_KEY is not set. Add it to the environment or .env"
        )
    return key


def _headers() -> dict[str, str]:
    return {"xi-api-key": _api_key(), "Content-Type": "application/json"}


def list_voices() -> list[VoiceMatch]:
    with httpx.Client(timeout=60.0) as client:
        resp = client.get(f"{API_BASE}/voices", headers=_headers())
        if resp.status_code >= 400:
            raise ElevenLabsError(f"list voices failed: {resp.status_code} {resp.text}")
        data = resp.json()
    voices: list[VoiceMatch] = []
    for item in data.get("voices", []):
        labels = item.get("labels") or {}
        desc = item.get("description") or ""
        if labels:
            desc = (desc + " " + " ".join(f"{k}:{v}" for k, v in labels.items())).strip()
        voices.append(
            VoiceMatch(
                voice_id=item["voice_id"],
                name=item.get("name") or "",
                description=desc,
                preview_url=item.get("preview_url"),
            )
        )
    return voices


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-zA-Zа-яА-ЯёЁ0-9]+", text.lower()) if len(t) > 2}


def score_voice(brief: str, voice: VoiceMatch) -> float:
    tokens = _tokens(brief)
    hay = f"{voice.name} {voice.description}".lower()
    if not tokens:
        return 0.0
    hits = sum(1 for t in tokens if t in hay)
    return hits / len(tokens)


def best_matches(brief: str, limit: int = 5) -> list[tuple[VoiceMatch, float]]:
    voices = list_voices()
    ranked = sorted(
        ((v, score_voice(brief, v)) for v in voices),
        key=lambda x: x[1],
        reverse=True,
    )
    positive = [pair for pair in ranked if pair[1] > 0]
    return (positive or ranked)[:limit]


def text_to_speech(
    *,
    text: str,
    voice_id: str,
    model_id: str | None = None,
    output_path: Path | None = None,
) -> bytes:
    model = model_id or DEFAULT_DIALOGUE_MODEL
    payload: dict[str, Any] = {
        "text": text,
        "model_id": model,
        "voice_settings": {
            "stability": 0.35,
            "similarity_boost": 0.75,
            "style": 0.4,
            "use_speaker_boost": True,
        },
    }
    with httpx.Client(timeout=120.0) as client:
        resp = client.post(
            f"{API_BASE}/text-to-speech/{voice_id}",
            headers={**_headers(), "Accept": "audio/mpeg"},
            json=payload,
        )
        if resp.status_code >= 400:
            raise ElevenLabsError(f"tts failed: {resp.status_code} {resp.text}")
        audio = resp.content
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(audio)
    return audio


def model_for_role(role: str) -> str:
    if role == "narrator":
        return DEFAULT_NARRATOR_MODEL
    return DEFAULT_DIALOGUE_MODEL
